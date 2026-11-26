Render deployment

1. Upload bot.py and requirements.txt to your GitHub repository.
2. In Render, create a Background Worker (recommended for a Telegram polling bot).
3. Build Command: pip install -r requirements.txt
4. Start Command: python bot.py
5. Add Environment Variables:
   BOT_TOKEN = your NEW Telegram bot token
   ADMIN_ID = your numeric Telegram user ID (optional)
6. Deploy.

Important:
- The old token shown in chat should be revoked with @BotFather. Never reuse it.
- Render cannot browse your Android phone's /storage/emulated/0/ directory.
- This bot only stores files that a user deliberately sends to the bot.
- Render's local disk may be temporary unless you attach a persistent disk.
