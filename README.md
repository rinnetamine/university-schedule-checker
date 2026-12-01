# TSI Schedule Checker

Checks the coming Saturday's classes on [my.tsi.lv](https://my.tsi.lv) once a day and posts to a Telegram group when something changes. Runs on GitHub Actions.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and add it to your group. To get the chat ID, send a message in the group and open `https://api.telegram.org/bot<TOKEN>/getUpdates`.
2. Add these secrets to the `.env` environment in the repo settings:
   `PORTAL_USERNAME`, `PORTAL_PASSWORD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (optional: `PORTAL_BASE_URL`, default `https://my.tsi.lv`).
3. Run **Check Student Schedule** once from the Actions tab. After that it runs daily at 06:17 UTC.

## Run locally

```bash
pip install -r requirements.txt
python -m src.main   # reads the same variables from env or a .env file
pytest
```
