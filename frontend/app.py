import os
import json
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="NucliaDB RAG Chat", layout="wide")

st.title("NucliaDB RAG Chat")

if "messages" not in st.session_state:
    st.session_state.messages = []

if st.button("New Chat"):
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("Ask a question")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    history_pairs = []
    current_user = None
    for m in st.session_state.messages:
        if m["role"] == "user":
            current_user = m["content"]
        elif m["role"] == "assistant" and current_user is not None:
            history_pairs.append({"user": current_user, "assistant": m["content"]})
            current_user = None

    payload = {
        "query": prompt,
        "history": history_pairs,
        "options": {
            # Add optional Nuclia /ask params here if needed
            # "top_k": 20,
            # "citations": "default",
        },
    }

    with st.chat_message("assistant"):
        placeholder = st.empty()
        answer_text = ""

        try:
            with requests.post(
                f"{BACKEND_URL}/api/ask", json=payload, stream=True, timeout=120
            ) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if not line:
                        continue
                    try:
                        obj = json.loads(line.decode("utf-8"))
                    except json.JSONDecodeError:
                        continue

                    # Handle common streaming shapes
                    item = obj.get("item", obj)
                    item_type = item.get("type") or item.get("item_type")

                    # Best-effort extraction of answer text
                    if item_type == "answer":
                        chunk = (
                            item.get("text")
                            or item.get("answer")
                            or item.get("chunk")
                            or ""
                        )
                        if chunk:
                            answer_text += chunk
                            placeholder.markdown(answer_text)
                    elif "answer" in item and isinstance(item.get("answer"), str):
                        answer_text += item["answer"]
                        placeholder.markdown(answer_text)

            if not answer_text.strip():
                answer_text = "No answer text received. Check stream parsing or Nuclia response format."
                placeholder.markdown(answer_text)

        except Exception as e:
            answer_text = f"Error: {e}"
            placeholder.markdown(answer_text)

        st.session_state.messages.append({"role": "assistant", "content": answer_text})
