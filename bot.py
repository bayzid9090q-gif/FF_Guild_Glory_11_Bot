import os
import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
PRIVATE_CHANNEL_ID = int(os.environ.get("PRIVATE_CHANNEL_ID", "-1003087197996"))

# The 3 users allowed to upload/update the APK.
ADMIN_IDS = {8296972506, 6905592655, 8040846447}

REQUIRED_REFERRALS = 5
DB_FILE = "bot.db"
APK_FILE = "panel.apk"


def db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            referred_by INTEGER,
            referrals INTEGER DEFAULT 0,
            unlocked INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn


def ensure_user(user_id, username=None):
    conn = db()
    row = conn.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,)).fetchone()
    if not row:
        conn.execute(
            "INSERT INTO users(user_id, username) VALUES(?, ?)",
            (user_id, username),
        )
    else:
        conn.execute(
            "UPDATE users SET username=? WHERE user_id=?",
            (username, user_id),
        )
    conn.commit()
    conn.close()


async def is_channel_member(bot, user_id):
    try:
        member = await bot.get_chat_member(PRIVATE_CHANNEL_ID, user_id)
        return member.status in ("creator", "administrator", "member")
    except Exception as e:
        log.warning("Channel membership check failed: %s", e)
        return False


def get_user(user_id):
    conn = db()
    row = conn.execute(
        "SELECT referrals, unlocked FROM users WHERE user_id=?",
        (user_id,),
    ).fetchone()
    conn.close()
    return row if row else (0, 0)


def add_referral(referrer_id):
    conn = db()
    row = conn.execute(
        "SELECT referrals FROM users WHERE user_id=?",
        (referrer_id,),
    ).fetchone()
    if row:
        referrals = row[0] + 1
        unlocked = 1 if referrals >= REQUIRED_REFERRALS else 0
        conn.execute(
            "UPDATE users SET referrals=?, unlocked=? WHERE user_id=?",
            (referrals, unlocked, referrer_id),
        )
        conn.commit()
    conn.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user.id, user.username)

    # /start REFERRER_ID
    if context.args:
        try:
            referrer_id = int(context.args[0])
            if referrer_id != user.id:
                conn = db()
                current = conn.execute(
                    "SELECT referred_by FROM users WHERE user_id=?",
                    (user.id,),
                ).fetchone()
                if current and current[0] is None:
                    ref_exists = conn.execute(
                        "SELECT user_id FROM users WHERE user_id=?",
                        (referrer_id,),
                    ).fetchone()
                    if ref_exists:
                        conn.execute(
                            "UPDATE users SET referred_by=? WHERE user_id=?",
                            (referrer_id, user.id),
                        )
                        conn.commit()
                        conn.close()
                        add_referral(referrer_id)
                    else:
                        conn.close()
                else:
                    conn.close()
        except ValueError:
            pass

    keyboard = [
        [InlineKeyboardButton("📢 Join Channel", url="https://t.me/")],
        [InlineKeyboardButton("✅ Check & Continue", callback_data="check")],
        [InlineKeyboardButton("👥 My Referrals", callback_data="ref")],
    ]

    await update.message.reply_text(
        "👋 Welcome!\n\n"
        f"Invite {REQUIRED_REFERRALS} people to unlock the APK.\n"
        "First join the required channel, then press Check & Continue.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    ensure_user(user_id, query.from_user.username)

    if query.data == "check":
        joined = await is_channel_member(context.bot, user_id)
        referrals, unlocked = get_user(user_id)

        if not joined:
            await query.edit_message_text(
                "❌ You have not joined the required channel yet.\n"
                "Join it first, then press /start and Check again."
            )
            return

        if referrals >= REQUIRED_REFERRALS or unlocked:
            if os.path.exists(APK_FILE):
                await query.message.reply_document(
                    document=open(APK_FILE, "rb"),
                    caption="✅ Unlocked! Here is your APK."
                )
            else:
                await query.message.reply_text(
                    "✅ You are unlocked, but the APK has not been uploaded yet."
                )
        else:
            await query.edit_message_text(
                f"❌ Not unlocked yet.\n\n"
                f"Your referrals: {referrals}/{REQUIRED_REFERRALS}\n"
                "Use your referral link to invite people."
            )

    elif query.data == "ref":
        referrals, unlocked = get_user(user_id)
        me = await context.bot.get_me()
        link = f"https://t.me/{me.username}?start={user_id}"
        await query.message.reply_text(
            f"👥 Referrals: {referrals}/{REQUIRED_REFERRALS}\n\n"
            f"🔗 Your referral link:\n{link}"
        )


async def apk_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not an admin.")
        return
    await update.message.reply_text("📦 Send the APK file now. I will save it as the current APK.")


async def receive_apk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    if not update.message.document:
        return

    document = update.message.document
    if not (document.file_name or "").lower().endswith(".apk"):
        await update.message.reply_text("❌ Please send an .apk file.")
        return

    tg_file = await document.get_file()
    await tg_file.download_to_drive(APK_FILE)
    await update.message.reply_text("✅ APK uploaded successfully.")


async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setapk", apk_command))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.Document.ALL, receive_apk))

    await app.run_polling()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
