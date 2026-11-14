# Student Schedule Telegram Bot

A lightweight Python bot that logs into your student portal, compares your current schedule against the last saved snapshot, and sends a notification to a Telegram group whenever classes are added, removed, or changed.

Designed to run **for free** on **GitHub Actions** (cron schedule, no credit card or server required).

## 1. Create Your Telegram Bot & Get the Group Chat ID

1. Message [@BotFather](https://t.me/BotFather) on Telegram and run `/newbot` to get your `TELEGRAM_BOT_TOKEN`.
2. Add the bot to your Telegram group.
3. Send a message in the group (e.g. `/start` or `hello`), then open:
   `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   Look for `"chat":{"id":-100...}` — that negative number is your `TELEGRAM_CHAT_ID`.

## 2. Customize the Portal Scraper

Edit `src/portal.py` to match your university's login form and schedule page:
- Update `LOGIN_PATH` and `SCHEDULE_PATH`
- Match the form field names in `login()` (inspect the login request in browser DevTools -> Network tab)
- Update `_parse_schedule()` to extract rows from your portal's HTML table (or JSON API)

## 3. Test Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in .env with your credentials and Telegram config
python -m src.main
```

Run tests with:

```bash
pytest
```

## 4. Host for Free on GitHub Actions

1. Push this project to a **private** GitHub repository (recommended so your portal URL/parser stays private, though secrets are always encrypted).
2. In your GitHub repo, go to **Settings -> Secrets and variables -> Actions** and add these repository secrets:
   - `PORTAL_BASE_URL`
   - `PORTAL_USERNAME`
   - `PORTAL_PASSWORD`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
3. Go to the **Actions** tab and run **Check Student Schedule** manually once via **Run workflow** to initialize `state.json`.
4. After that, GitHub Actions will automatically check your schedule every 30 minutes and post to your Telegram group whenever something changes.
