"""商家分层运营助手核心：护栏 + 知识库检索 + 规则分层 + 日志 + 评测。"""
from __future__ import annotations

import datetime
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import tiering

BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
LOG_PATH = LOG_DIR / "requests.jsonl"

PROMPT_VERSION = "v0.2.0"

BLOCKED_PATTERNS = [r"密码", r"身份证号", r"信用卡"]
MAX_INPUT_LEN = 2000


def guardrail(text: str) -> Dict[str, Any]:
    if not text or not text.strip():
        return {"ok": False, "reason": "输入为空"}
    if len(text) > MAX_INPUT_LEN:
        return {"ok": False, "reason": f"输入超过 {MAX_INPUT_LEN} 字"}
    for pat in BLOCKED_PATTERNS:
        if re.search(pat, text):
            return {"ok": False, "reason": "输入包含敏感信息，请移除后再试"}
    return {"ok": True, "reason": ""}


def _render_profile(profile: Dict[str, Any]) -> str:
    m = profile["metrics"]
    lines = [
        f"### 分层结果：【{profile['tier']}】{profile['merchant_name']}",
        f"- 品类：{profile['category']}",
        f"- 月 GMV：${m['monthly_gmv_usd']:,}｜增速：{m['growth_rate']}%｜"
        f"OTD：{m['fulfillment_otd']}%｜活跃 SKU：{m['active_sku']}｜"
        f"达人合作：{'是' if m['creator_cooperation'] else '否'}",
        f"- 合规状态：{m['compliance_status']}",
        "- 判定依据：" + "；".join(profile["reasons"]),
        f"- 推荐打法：{profile['playbook']}",
        f"- 背景备注：{profile['notes']}",
    ]
    if profile["knowledge_base"]:
        lines.append("\n**知识库口径**\n" + profile["knowledge_base"])
    return "\n".join(lines)


class MerchantOpsAssistant:
    def __init__(self) -> None:
        self.merchants = tiering.load_merchants()
        self.kb_sections = tiering.load_kb_sections()

    def chat(self, query: str) -> Dict[str, Any]:
        started = time.time()
        check = guardrail(query)
        if not check["ok"]:
            reply = f"无法处理：{check['reason']}"
            self._log(query, reply, "blocked", None, None)
            return {"reply": reply, "status": "blocked", "tier": None, "profile": None,
                    "latency_ms": 0}

        merchant = tiering.find_merchant(query, self.merchants)
        if merchant is None:
            reply = "未在样本库中匹配到该商家。可输入商家名称、ID（如 M001）或品类关键词。"
            self._log(query, reply, "not_found", None, None)
            return {"reply": reply, "status": "not_found", "tier": None, "profile": None,
                    "latency_ms": int((time.time() - started) * 1000)}

        tier, reasons = tiering.classify(merchant)
        _, kb_body = tiering.retrieve_kb(tier, self.kb_sections)
        profile = tiering.build_profile(merchant, tier, reasons, kb_body)
        reply = _render_profile(profile)

        latency_ms = int((time.time() - started) * 1000)
        self._log(query, reply, "ok", tier, profile["merchant_id"])
        return {
            "reply": reply,
            "status": "ok",
            "tier": tier,
            "profile": profile,
            "latency_ms": latency_ms,
        }

    def _log(self, query: str, reply: str, status: str,
             tier: Optional[str], merchant_id: Optional[str]) -> None:
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            record = {
                "ts": datetime.datetime.utcnow().isoformat() + "Z",
                "prompt_version": PROMPT_VERSION,
                "status": status,
                "tier": tier,
                "merchant_id": merchant_id,
                "latency_ms": 0,
                "user": query,
                "reply": reply,
            }
            with LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            # 托管环境目录只读时，日志可静默降级，不阻断主流程。
            pass


def run_eval(samples_path: str | Path) -> Dict[str, Any]:
    samples = json.loads(Path(samples_path).read_text(encoding="utf-8"))
    assistant = MerchantOpsAssistant()
    passed = 0
    rows: List[Dict[str, Any]] = []

    for sample in samples:
        result = assistant.chat(sample["question"])
        if "expected_tier" in sample:
            ok = result["tier"] == sample["expected_tier"]
        else:
            ok = result["status"] == sample["expected_status"]
        passed += int(ok)
        rows.append({
            "question": sample["question"],
            "expected": sample.get("expected_tier") or sample.get("expected_status"),
            "actual": result["tier"] or result["status"],
            "passed": ok,
        })

    return {
        "total": len(samples),
        "passed": passed,
        "pass_rate": round(passed / len(samples), 2) if samples else 0,
        "rows": rows,
    }
