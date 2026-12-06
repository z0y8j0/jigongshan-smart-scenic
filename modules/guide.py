"""Coze guide API; credentials are provided by environment variables."""
import os
import uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify, Response, stream_with_context

ROOT = Path(__file__).resolve().parents[1]
app = Flask(__name__, template_folder=str(ROOT / "templates"))


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify({"error": "请输入问题"}), 400
    token, bot_id = os.getenv("COZE_API_TOKEN"), os.getenv("COZE_BOT_ID")
    if not token or not bot_id:
        return jsonify({"error": "请先配置 COZE_API_TOKEN 和 COZE_BOT_ID"}), 503
    from cozepy import Coze, TokenAuth, Message, ChatEventType, COZE_CN_BASE_URL
    client = Coze(auth=TokenAuth(token=token), base_url=COZE_CN_BASE_URL)

    def generate():
        for event in client.chat.stream(
            bot_id=bot_id,
            user_id=uuid.uuid4().hex,
            additional_messages=[Message.build_user_question_text(prompt)],
        ):
            if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA:
                yield event.message.content

    return Response(stream_with_context(generate()), content_type="text/event-stream; charset=utf-8")
