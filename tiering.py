"""商家分层规则引擎 + 知识库检索。

离线确定性规则：不依赖大模型即可给出分层标签、依据和打法；
接入真实模型后，可在此结果之上生成自然语言解读。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent
MERCHANTS_PATH = BASE_DIR / "data" / "merchants.json"
KB_PATH = BASE_DIR / "knowledge" / "tiering_rules.md"

PLAYBOOKS: Dict[str, str] = {
    "S": "标杆共创：优先接入新工具/新流量位，联合达人产出标杆内容，沉淀可复制 SOP，纳入生态合伙人候选。",
    "A": "腰部晋升：补履约与达人合作短板，匹配样品资源，定期复盘增长瓶颈，冲刺头部。",
    "B": "孵化扶持：按基础 SOP 补 SKU 与内容，指导定价与详情页，小步测试达人合作。",
    "C": "观察整改：合规问题先整改，整改期不分配资源；低活商家限期提升，长期无改善则淘汰。",
}


def load_merchants() -> List[Dict[str, Any]]:
    return json.loads(MERCHANTS_PATH.read_text(encoding="utf-8"))


def find_merchant(query: str, merchants: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """按商家 ID、名称或品类关键词匹配；无匹配返回 None。"""
    q = query.strip().lower()
    if not q:
        return None

    for m in merchants:
        if m["id"].lower() == q or m["name"].lower() in q or q in m["name"].lower():
            return m

    best: Optional[Dict[str, Any]] = None
    best_score = 0
    for m in merchants:
        keywords = [m["name"], m["category"], m["id"]]
        score = sum(1 for k in keywords if k.lower() in q)
        if score > best_score:
            best, best_score = m, score
    return best if best_score > 0 else None


def classify(m: Dict[str, Any]) -> Tuple[str, List[str]]:
    """按确定性规则给出分层标签与判定依据。"""
    reasons: List[str] = []

    if m["compliance_status"] != "ok":
        reasons.append("合规状态异常，按规则进入观察/整改层")
        return "C", reasons

    if (
        m["monthly_gmv_usd"] >= 100000
        and m["growth_rate"] >= 30
        and m["fulfillment_otd"] >= 90
        and m["creator_cooperation"]
    ):
        reasons.append("GMV、增速、履约 OTD、达人合作四项均达到标杆线")
        return "S", reasons

    if m["monthly_gmv_usd"] >= 30000 or m["growth_rate"] >= 20:
        reasons.append("腰部体量或增速达标，具备晋升头部潜力")
        return "A", reasons

    if m["monthly_gmv_usd"] >= 5000:
        reasons.append("已动销但体量中等，纳入孵化扶持")
        return "B", reasons

    reasons.append("体量偏低、动销下滑或履约偏弱，进入观察池")
    return "C", reasons


def load_kb_sections() -> Dict[str, str]:
    text = KB_PATH.read_text(encoding="utf-8")
    sections: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def retrieve_kb(tier: str, sections: Dict[str, str]) -> Tuple[str, str]:
    for header, body in sections.items():
        if header.startswith(tier):
            return header, body
    return "", ""


def build_profile(m: Dict[str, Any], tier: str, reasons: List[str], kb_body: str) -> Dict[str, Any]:
    return {
        "merchant_id": m["id"],
        "merchant_name": m["name"],
        "category": m["category"],
        "tier": tier,
        "reasons": reasons,
        "playbook": PLAYBOOKS[tier],
        "metrics": {
            "monthly_gmv_usd": m["monthly_gmv_usd"],
            "growth_rate": m["growth_rate"],
            "active_sku": m["active_sku"],
            "fulfillment_otd": m["fulfillment_otd"],
            "compliance_status": m["compliance_status"],
            "creator_cooperation": m["creator_cooperation"],
        },
        "knowledge_base": kb_body,
        "notes": m["notes"],
    }
