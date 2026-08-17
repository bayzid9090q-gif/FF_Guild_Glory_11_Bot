import os
import asyncio
from telegram import Update
from telegram.ext import Application

from bot import start, callback, apk_command, receive_apk


async def handle_update(data):
    token = os.environ["BOT_TOKEN"]

    app = (
        Application.builder()
        .token(token)
        .build()
    )

    from telegram.ext import (
        CommandHandler,
        CallbackQueryHandler,
        MessageHandler,
        filters,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setapk", apk_command))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.Document.ALL, receive_apk))

    await app.initialize()
    await app.process_update(Update.de_json(data, app.bot))
    await app.shutdown()


async def _run(data):
    await handle_update(data)


def handler(request):
    # Vercel Python entrypoint.
    if request.method != "POST":
        return {
            "statusCode": 200,
            "body": "Telegram webhook is running."
        }

    import json
    data = request.body
    if isinstance(data, bytes):
        data = data.decode("utf-8")

    asyncio.run(_run(json.loads(data)))

    return {
        "statusCode": 200,
        "body": "OK"
    }
