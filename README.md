# Telegram Game Bot

A small Telegram mini-game bot built with Python and aiogram 3. It uses long polling, so it runs as a background worker and does not need a public web URL.

## Games

- Trivia questions
- Telegram dice
- Rock Paper Scissors
- Reaction challenge
- Hourly free demo point and points balance

All points are in-memory demo points. They are not Telegram Stars, have no cash value, and cannot be purchased or withdrawn. Balances and cooldowns reset when the process restarts. This is not a payment or wallet integration.

## Deploy on Render

1. Create a bot with [@BotFather](https://t.me/BotFather) if you have not already, and copy its token. **Never commit the token or paste it into a public issue or chat.** If it has been exposed, revoke it with BotFather and generate a new one.
2. In Render, choose **New → Blueprint**, connect this GitHub repository, and select the `copilot/telegram-bot-deployment` branch (or merge this branch into `main` and deploy `main`). Render reads `render.yaml` and creates a background worker.
3. In the new service's **Environment** settings, add `BOT_TOKEN` with the current token from BotFather. Do not put the value in `render.yaml` or GitHub.
4. Save the environment variable and deploy. Check the Render service logs for `Starting Telegram bot polling` and confirm there are no authentication or polling errors.
5. Find the bot username in BotFather and open `https://t.me/<bot_username>`, then send `/start`.

The Blueprint config uses Render's `starter` background-worker plan. A continuously running polling worker needs an always-on Render background worker; confirm current plan pricing in Render before creating it. A free web service is not a substitute for this worker.

If Render says the blueprint already exists or does not show the branch, import the repository manually as a **Background Worker** with runtime **Python**, build command `pip install -r requirements.txt`, start command `python bot.py`, and set the `BOT_TOKEN` environment variable in Render.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a local `.env` file (never commit it):

```dotenv
BOT_TOKEN=your_bot_token_here
```

Start polling:

```bash
python bot.py
```

Use `/start`, `/help`, and `/balance` in Telegram. `HIVIEWS_API_KEY`, `MGRAM_API_KEY`, and `ADMIN_ID` are not needed by this version.
