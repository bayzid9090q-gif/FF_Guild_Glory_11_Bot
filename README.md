# Vercel Telegram Bot

Files:
- bot.py
- api/webhook.py
- vercel.json
- requirements.txt

## Vercel Environment Variables

BOT_TOKEN = your BotFather token
PRIVATE_CHANNEL_ID = -1003087197996

## Deploy

Webhook endpoint:
https://YOUR-PROJECT.vercel.app/api/webhook

Set Telegram webhook:
https://api.telegram.org/botYOUR_TOKEN/setWebhook?url=https://YOUR-PROJECT.vercel.app/api/webhook

## Admins

The current APK upload admins are:
8296972506
6905592655
8040846447

Use /setapk and then send an APK.

IMPORTANT:
Vercel serverless storage is not persistent. The APK file and SQLite database are only suitable as a temporary/simple setup. For reliable persistent referral/APK data, use external storage/database such as Supabase/Postgres/object storage.

IMPORTANT:
Replace the Join Channel button URL in bot.py with your real private/public channel invite link before deployment.
