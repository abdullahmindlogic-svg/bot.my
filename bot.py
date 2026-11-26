import os
import io
import zipfile
import logging
from pathlib import Path

import telebot
from telebot import types

# Set these in Render -> Environment:
# BOT_TOKEN = your new Telegram bot token
# ADMIN_ID = your Telegram numeric user ID (optional)

TOKEN = os.getenv("9125646115:AAFxhJEzoHgdSJM--9q7p61QR8wnHnbtGt0", "").strip()
ADMIN_ID = os.getenv("7967286040", "").strip()

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it in Render Environment Variables.")

bot = telebot.TeleBot(TOKEN, parse_mode=None)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = Path(os.getenv("DATA_DIR", "user_files"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

def user_dir(user_id: int) -> Path:
    folder = DATA_DIR / str(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    return folder

def safe_name(name: str) -> str:
    # Prevent directory traversal and keep a usable filename.
    name = Path(name or "uploaded_file").name
    return "".join(c for c in name if c.isalnum() or c in "._- ()")[:120] or "uploaded_file"

def main_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("📁 My uploaded files", callback_data="my_files"),
        types.InlineKeyboardButton("🗜 Create ZIP", callback_data="make_zip")
    )
    kb.row(types.InlineKeyboardButton("ℹ️ Help", callback_data="help"))
    return kb

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "Hello! 🤖\\n\\nSend me a photo, video, or document to store it in your bot workspace. "
        "You can list your uploaded files or create a ZIP archive from them.",
        reply_markup=main_keyboard()
    )
    if ADMIN_ID and str(message.from_user.id) == ADMIN_ID:
        try:
            bot.send_message(int(ADMIN_ID), f"Bot started by user {message.from_user.id}.")
        except Exception:
            logger.exception("Admin notification failed")

@bot.message_handler(commands=["help"])
def help_command(message):
    bot.reply_to(
        message,
        "Commands:\\n/start — Open menu\\n/help — Show help\\n\\n"
        "Send a photo, video, or document to save it in your own workspace. "
        "Use the menu to view your files or create a ZIP."
    )

@bot.message_handler(content_types=["document", "photo", "video", "audio", "voice"])
def save_upload(message):
    try:
        if message.document:
            file_id = message.document.file_id
            original_name = message.document.file_name or f"document_{message.message_id}"
        elif message.photo:
            file_id = message.photo[-1].file_id
            original_name = f"photo_{message.message_id}.jpg"
        elif message.video:
            file_id = message.video.file_id
            original_name = message.video.file_name or f"video_{message.message_id}.mp4"
        elif message.audio:
            file_id = message.audio.file_id
            original_name = message.audio.file_name or f"audio_{message.message_id}.mp3"
        else:
            file_id = message.voice.file_id
            original_name = f"voice_{message.message_id}.ogg"

        file_info = bot.get_file(file_id)
        content = bot.download_file(file_info.file_path)
        filename = safe_name(original_name)
        destination = user_dir(message.from_user.id) / filename

        # Avoid overwriting an earlier upload with the same name.
        stem, suffix = destination.stem, destination.suffix
        counter = 1
        while destination.exists():
            destination = user_dir(message.from_user.id) / f"{stem}_{counter}{suffix}"
            counter += 1

        destination.write_bytes(content)
        bot.reply_to(message, f"✅ Saved: {destination.name}")
    except Exception as exc:
        logger.exception("Upload failed")
        bot.reply_to(message, f"Could not save that file: {exc}")

@bot.callback_query_handler(func=lambda call: call.data == "help")
def help_callback(call):
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        "Send a photo, video, audio, voice message, or document. "
        "Files are stored separately for each Telegram user."
    )

@bot.callback_query_handler(func=lambda call: call.data == "my_files")
def list_files(call):
    bot.answer_callback_query(call.id)
    folder = user_dir(call.from_user.id)
    files = sorted(p for p in folder.iterdir() if p.is_file())
    if not files:
        bot.send_message(call.message.chat.id, "You have not uploaded any files yet.")
        return

    lines = [f"📄 {p.name} ({p.stat().st_size:,} bytes)" for p in files[:50]]
    more = f"\\n…and {len(files) - 50} more." if len(files) > 50 else ""
    bot.send_message(call.message.chat.id, "Your uploaded files:\\n" + "\\n".join(lines) + more)

@bot.callback_query_handler(func=lambda call: call.data == "make_zip")
def make_zip(call):
    bot.answer_callback_query(call.id)
    folder = user_dir(call.from_user.id)
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() != ".zip")
    if not files:
        bot.send_message(call.message.chat.id, "Upload some files first, then create a ZIP.")
        return

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, arcname=path.name)
    buffer.seek(0)
    buffer.name = "my_files.zip"
    bot.send_document(call.message.chat.id, buffer, caption="🗜 Your ZIP archive")

@bot.message_handler(func=lambda message: True)
def fallback(message):
    bot.reply_to(message, "Use /start to open the menu, or send me a photo, video, or document.")

if __name__ == "__main__":
    logger.info("Starting Telegram bot polling...")
    bot.infinity_polling(timeout=30, long_polling_timeout=30, skip_pending=True)
