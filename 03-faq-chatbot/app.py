"""
FAQ chatbot web app.

    pip install flask anthropic
    python app.py              # http://localhost:5000
    DEMO_MODE=1 python app.py  # without an API key (keyword lookup)
"""

import os

from flask import Flask, jsonify, render_template, request

import bot

app = Flask(__name__)
MAX_QUESTION_CHARS = 1000


@app.get("/")
def index():
    return render_template("index.html", business=bot.BUSINESS)


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    history = data.get("messages")
    if not isinstance(history, list) or not history:
        return jsonify(error="messages must be a non-empty list"), 400

    # only accept plain user/assistant text turns, ending with the user
    clean = [
        {"role": m["role"], "content": str(m["content"])[:MAX_QUESTION_CHARS]}
        for m in history
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and str(m.get("content", "")).strip()
    ]
    while clean and clean[0]["role"] != "user":
        clean.pop(0)
    if not clean or clean[-1]["role"] != "user":
        return jsonify(error="last message must be from the user"), 400

    reply, mode = bot.answer(clean)
    return jsonify(reply=reply, mode=mode)


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)), debug=False)
