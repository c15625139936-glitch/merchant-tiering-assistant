"""Streamlit 界面：商家分层运营助手。

本地运行：
    pip install -r requirements.txt
    streamlit run app_streamlit.py
"""
import streamlit as st

from assistant_core import MerchantOpsAssistant, PROMPT_VERSION

st.set_page_config(page_title="商家分层运营助手", page_icon="🏷️")
st.title("🏷️ 商家分层运营助手")
st.caption(f"生态运营作品集 Demo · 提示词版本 {PROMPT_VERSION}")

if "messages" not in st.session_state:
    st.session_state.messages = []

assistant = MerchantOpsAssistant()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("输入商家名称 / ID（如 M001）/ 品类关键词"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    result = assistant.chat(prompt)
    st.session_state.messages.append({"role": "assistant", "content": result["reply"]})
    with st.chat_message("assistant"):
        st.markdown(result["reply"])
        st.caption(f"状态：{result['status']} · 耗时 {result['latency_ms']} ms")

    if result["profile"]:
        p = result["profile"]
        st.sidebar.subheader("分层画像")
        st.sidebar.metric("分层标签", p["tier"])
        st.sidebar.json(p["metrics"])
