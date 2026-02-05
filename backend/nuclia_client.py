import os
import json
import requests

DEFAULT_TIMEOUT = int(os.getenv("NUCLIA_REQUEST_TIMEOUT", "60"))

def _auth_headers():
    api_key = os.getenv("NUCLIA_API_KEY", "").strip()
    return {
        "Content-Type": "application/json",
        "X-NUCLIA-SERVICEACCOUNT": f"Bearer {api_key}",
        "x-ndb-client": "api",
    }

def _base_url():
    base = os.getenv("NUCLIA_KB_URL", "").strip()
    return base.rstrip("/")

def _format_history(history):
    if not history:
        return "None"
    lines = []
    for i, h in enumerate(history, start=1):
        user = h.get("user", "").strip()
        assistant = h.get("assistant", "").strip()
        lines.append(f"{i}. User: {user}\n   Assistant: {assistant}")
    return "\n".join(lines)

def build_ask_payload(query, history, options=None):
    system_prompt = os.getenv(
        "NUCLIA_SYSTEM_PROMPT",
        "You are a helpful assistant. Use only the provided context. If unsure, say you do not know.",
    )
    user_prompt_template = os.getenv(
        "NUCLIA_USER_PROMPT",
        "Conversation history:\n{{history}}\n\nRetrieved context:\n{context}\n\nQuestion:\n{question}",
    )

    # Inject chat history into the user prompt template.
    user_prompt = user_prompt_template.replace("{{history}}", _format_history(history))

    # Best-effort chat context list for /ask (matches the example usage in docs).
    # If your NucliaDB expects a different schema, adjust this in one place.
    context_list = [
        {"question": h.get("user", ""), "answer": h.get("assistant", "")}
        for h in history
    ]

    payload = {
        "query": query,
        "context": context_list,
        "prompt": {
            "system": system_prompt,
            "user": user_prompt,
        },
    }

    if options:
        payload.update(options)

    return payload

def ask_stream(query, history, options=None):
    url = f"{_base_url()}/ask"
    payload = build_ask_payload(query, history, options)
    resp = requests.post(
        url, headers=_auth_headers(), json=payload, stream=True, timeout=DEFAULT_TIMEOUT
    )
    resp.raise_for_status()
    return resp

def find(body):
    url = f"{_base_url()}/find"
    resp = requests.post(url, headers=_auth_headers(), json=body, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()

def search(body):
    url = f"{_base_url()}/search"
    resp = requests.post(url, headers=_auth_headers(), json=body, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()

def get_resource(rid):
    url = f"{_base_url()}/resource/{rid}"
    resp = requests.get(url, headers=_auth_headers(), timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()
