# Calc Review Bot

Discord bot for tracking VS Battles calc reviews.

## What it does

- Watches a dedicated calc channel for links.
- Posts a review embed and pings the reviewer role.
- Adds the review reaction.
- Counts reactions from users with the reviewer role.
- Marks the calc as resolved when the minimum review count is reached.

## Configuration

The bot is configured for:

```text
CALC_CHANNEL_ID=1515749805022773400
REVIEWER_ROLE_ID=1515750138176602303
MIN_REVIEWS=2
```

The bot token must be provided as an environment variable:

```text
DISCORD_BOT_TOKEN=your_token_here
```

Do not commit the real token to GitHub.

## Run locally on Windows CMD

```bat
python -m pip install -r requirements.txt
set DISCORD_BOT_TOKEN=your_token_here
python calc_bot.py
```

## Run locally on PowerShell

```powershell
python -m pip install -r requirements.txt
$env:DISCORD_BOT_TOKEN="your_token_here"
python calc_bot.py
```

## Deploy

Deploy this as a worker/background process. The start command is:

```text
python calc_bot.py
```

On Railway or another host, set `DISCORD_BOT_TOKEN` in the service environment variables.
