---
title: Merchant Tiering Assistant (streamlit)
sdk: streamlit
app_file: app.py
url: https://merchant-tiering-assistant-greaeun94xkqdrj7m5wprf.streamlit.app/
---

# 商家分层运营助手 · 生态运营作品集 Demo

把电商/产业带商家的分层运营流程产品化：输入商家名称、ID 或品类关键词，
系统基于样本知识库与确定性规则，输出 **S/A/B/C 分层标签、判定依据、对应打法和知识库口径**。
配套 Gradio / Streamlit 双界面、请求日志、离线评测，可直接部署到 Hugging Face Spaces 作为作品集。

> 样本数据为虚构示例，仅用于演示产品逻辑，不对应真实商家或真实经营数据。

## 一、这个项目对应岗位的什么能力

| 生态运营岗位要求 | 本项目落点 |
|---|---|
| 挖掘行业用户需求、理解用户分层与工作流 | `data/merchants.json` 沉淀商家画像维度；`knowledge/tiering_rules.md` 沉淀分层口径 |
| 标杆应用共创：场景定义、评测与迭代 | 规则可解释、依据可追溯；`eval/samples.json` 做回归评测，改规则后看通过率 |
| 运营与商业化：分层策略、指标关注 | 每层输出对应打法和关注指标（GMV、增速、OTD、达人合作、NDR 等） |
| 协同产品/运营落地 | 规则引擎与界面分离，后续可接真实后台数据、接大模型生成解读 |

## 二、功能清单

- **商家检索**：按 ID、名称、品类关键词匹配样本库；未匹配明确提示。
- **规则分层**：S / A / B / C 四级，输出判定依据，规则可解释、不依赖模型黑盒。
- **知识库口径**：检索对应层级的准入条件、运营策略、关注指标并附在结果中。
- **分层画像**：GMV、增速、活跃 SKU、履约 OTD、合规状态、达人合作等维度一览。
- **输入护栏**：拦截空输入、超长输入、密码/身份证/信用卡等敏感信息。
- **日志观测**：每轮请求记录时间、版本、状态、分层、商家 ID、耗时、问答内容。
- **离线评测**：6 条样本覆盖 S/A/B/C、未匹配、护栏拦截，当前通过率 100%。
- **双界面**：同一核心分别接 Gradio 与 Streamlit，可部署两个 Space 对照。

## 三、目录结构

```
merchant_tiering_demo/
├── assistant_core.py      # 核心：护栏、检索、分层编排、日志、评测
├── tiering.py            # 规则引擎 + 知识库检索
├── data/
│   └── merchants.json     # 样本商家画像（虚构）
├── knowledge/
│   └── tiering_rules.md   # 分层规则与打法知识库
├── eval/
│   └── samples.json       # 评测样本集
├── app_gradio.py         # Gradio 界面
├── app_streamlit.py      # Streamlit 界面
├── requirements.txt
└── logs/                  # 运行日志（不入库）
```

## 四、本地运行

```bash
cd merchant_tiering_demo
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Gradio 版
python app_gradio.py

# Streamlit 版（另开终端）
streamlit run app_streamlit.py

# 跑离线评测
python -c "from assistant_core import run_eval; import json; print(json.dumps(run_eval('eval/samples.json'), ensure_ascii=False, indent=2))"
```

## 五、部署到 Hugging Face Spaces

一个 Space 选一种 SDK，建议各做一个：

1. 新建 Space，SDK 选 **Gradio** 或 **Streamlit**；
2. 上传文件时把主程序重命名为 `app.py`，连同 `assistant_core.py`、`tiering.py`、`data/`、`knowledge/`、`requirements.txt` 一起上传；
3. Spaces 自动安装依赖并启动；
4. Space 的 `README.md` 顶部 YAML：

```yaml
---
title: Merchant Tiering Assistant
sdk: gradio          # 或 streamlit
app_file: app.py
---
```

## 六、面试口述脚本（1 分钟版）

> 我做了一个商家分层运营助手的作品集项目。样本库沉淀了商家的 GMV、增速、SKU、履约、合规、达人合作等维度；
> 规则引擎把商家分成 S/A/B/C 四层，每层有明确准入条件和对应打法，结果附带知识库口径，判定依据可追溯。
> 我配套了请求日志和离线评测，改规则后可以回归验证；界面用 Gradio 和 Streamlit 各做了一版，部署在公开 Space。
> 这个项目对应生态运营里的用户分层、标杆共创和分层商业化策略；下一步可以接真实后台数据，并用大模型在规则结果之上生成自然语言解读。

## 七、后续可扩展方向

1. **接真实数据**：把 `merchants.json` 换成后台导出表，规则口径对齐平台实际指标；
2. **大模型解读**：规则结果作为确定性底座，模型只负责生成话术和复盘建议，降低幻觉；
3. **看板**：从日志聚合各层商家数量、迁移率、拦截率、平均耗时；
4. **伙伴视角**：扩展 ISV/服务商分层，输出接入优先级和共创建议；
5. **评测升级**：加入人工评分表，对比规则调整前后的分层一致性。
