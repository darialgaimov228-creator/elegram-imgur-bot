import os
import secrets
from pathlib import Path

import requests
from flask import Flask, request, abort

app = Flask(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
IMGUR_CLIENT_ID = os.environ["IMGUR_CLIENT_ID"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
TELEGRAM_FILE_API = f"https://api.telegram.org/file/bot{BOT_TOKEN}"

# Chats that have enabled image-upload mode.
waiting_chats = set()


def telegram(method, payload=None):
    response = requests.post(
        f"{TELEGRAM_API}/{method}",
        json=payload or {},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")
    return data["result"]


def send_message(chat_id, text):
    telegram("sendMessage", {"chat_id": chat_id, "text": text})


def get_telegram_file(file_id):
    info = telegram("getFile", {"file_id": file_id})
    file_path = info.get("file_path")
    if not file_path:
        raise RuntimeError("Telegram did not return a file path")

    download = requests.get(f"{TELEGRAM_FILE_API}/{file_path}", timeout=60)
    download.raise_for_status()
    return download.content, Path(file_path).name


def upload_to_imgur(image_bytes, filename):
    response = requests.post(
        "https://api.imgur.com/3/image",
        headers={"Authorization": f"Client-ID {IMGUR_CLIENT_ID}"},
        data={"title": filename},
        files={"image": (filename, image_bytes)},
        timeout=60,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("success") or not result.get("data", {}).get("link"):
        raise RuntimeError(f"Imgur upload failed: {result}")
    return result["data"]["link"]


def handle_update(update):
    message = update.get("message") or update.get("edited_message")
    if not message:
        return

    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()

    if text.startswith("/start"):
        send_message(
            chat_id,
            "Привет! Отправь /imgur, чтобы включить загрузку скриншотов в Imgur. "
            "Для выключения режима используй /cancel.",
        )
        return

    if text.startswith("/imgur"):
        waiting_chats.add(chat_id)
        send_message(chat_id, "Режим Imgur включён. Присылай скриншоты.")
        return

    if text.startswith("/cancel"):
        waiting_chats.discard(chat_id)
        send_message(chat_id, "Режим Imgur выключен.")
        return

    if chat_id not in waiting_chats:
        return

    file_id = None
    filename = "image"

    photos = message.get("photo")
    if photos:
        file_id = photos[-1]["file_id"]
        filename = "telegram_photo.jpg"
    elif message.get("document"):
        document = message["document"]
        if not document.get("mime_type", "").startswith("image/"):
            send_message(chat_id, "Пожалуйста, отправь изображение или скриншот.")
            return
        file_id = document["file_id"]
        filename = document.get("file_name") or "image"

    if not file_id:
        return

    try:
        image_bytes, telegram_filename = get_telegram_file(file_id)
        if len(image_bytes) > 20 * 1024 * 1024:
            send_message(chat_id, "Файл слишком большой. Максимальный размер — 20 МБ.")
            return

        link = upload_to_imgur(image_bytes, filename or telegram_filename)
        send_message(chat_id, f"Готово! Ссылка на изображение:\n{link}")
    except Exception:
        app.logger.exception("Image upload failed")
        send_message(chat_id, "Не удалось загрузить изображение. Попробуй ещё раз.")


@app.get("/")
def health():
    return "Telegram Imgur bot is running."


@app.post("/telegram/<path:secret>")
def webhook(secret):
    if not secrets.compare_digest(secret, WEBHOOK_SECRET):
        abort(403)

    update = request.get_json(silent=True)
    if update:
        try:
            handle_update(update)
        except Exception:
            app.logger.exception("Failed to process Telegram update")
    return "OK"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))
