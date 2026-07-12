# Paisa Bot — Setup & Deploy Guide

## Step 1: Create your Telegram bot
1. Open Telegram → search `@BotFather`
2. Send `/newbot`
3. Name: `Paisa Tracker`, Username: `yourname_paisa_bot`
4. Copy the token it gives you

## Step 2: Push code to GitHub
1. Go to github.com → New repository → name it `paisa-bot` → Create
2. Upload all these files (bot.py, requirements.txt, Dockerfile, railway.json)

## Step 3: Deploy on Railway
1. Go to railway.app → Login with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your `paisa-bot` repo
4. Once imported, go to your project → Variables tab
5. Add variable:
   - Key:   BOT_TOKEN
   - Value: (paste your token from BotFather)
6. Click Deploy

Bot goes live in ~2 minutes. Runs 24/7 for free.

## How to message the bot
Just type naturally:
- `Zomato 450`
- `Paid 1200 for petrol`
- `SIP 5000 done`
- `1.5k on amazon`
- `Gym 999`

## Commands
- `/summary` — this month's breakdown with category bars
- `/history` — last 10 entries
- `/insights` — leaks + cut suggestions
- `/delete` — remove last entry
- `/help` — show all commands

## Note on data
Railway's free tier uses ephemeral storage — data resets if the container restarts.
To persist data permanently, add a Railway Volume (free, 1GB) in the Railway dashboard:
Settings → Volumes → Add Volume → mount path: /tmp
