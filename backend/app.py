import os
from flask import Flask, request, Response, jsonify, stream_with_context
from dotenv import load_dotenv
import nuclia_client as client

load_dotenv()

app = Flask(__name__)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/ask")
def api_ask():
    data = request.get_json(force=True, silent=True) or {}
    query = data.get("query", "").strip()
    history = data.get("history", [])
    options = data.get("options", {})

    if not query:
        return jsonify({"error": "Missing 'query'"}), 400

    upstream = client.ask_stream(query=query, history=history, options=options)

    def generate():
        for line in upstream.iter_lines():
            if line:
                yield line + b"\n"

    return Response(
        stream_with_context(generate()),
        status=upstream.status_code,
        mimetype="application/x-ndjson",
    )

@app.post("/api/find")
def api_find():
    body = request.get_json(force=True, silent=True) or {}
    result = client.find(body)
    return jsonify(result)

@app.post("/api/search")
def api_search():
    body = request.get_json(force=True, silent=True) or {}
    result = client.search(body)
    return jsonify(result)

@app.get("/api/resource/<rid>")
def api_resource(rid):
    result = client.get_resource(rid)
    return jsonify(result)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)
