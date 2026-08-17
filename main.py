import os
import sqlite3
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)


# =========================================================
# SETTINGS
# =========================================================

BOT_TOKEN = os.environ["BOT_TOKEN"]

PRIVATE_CHANNEL_ID = int(
    os.environ["PRIVATE_CHANNEL_ID"]
)

CHANNEL_LINK = "https://t.me/+uz0FqdkLHLhhZjVl"

# ৩ জন Admin
ADMIN_IDS = {
    8040846447,
    8296972506,
    6905592655
}

REQUIRED_REFERRALS = 5


# =========================================================
# LOGGING
# =========================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)


# =========================================================
# DATABASE
# =========================================================

db = sqlite3.connect(
    "bot.db",
    check_same_thread=False
)

cursor = db.cursor()


cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    referred_by INTEGER,
    referrals INTEGER DEFAULT 0,
    unlocked INTEGER DEFAULT 0
)
""")


cursor.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")


db.commit()


# =========================================================
# USER FUNCTIONS
# =========================================================

def add_user(
    user_id,
    username,
    referred_by=None
):

    cursor.execute(
        "SELECT user_id FROM users WHERE user_id=?",
        (user_id,)
    )

    # User already exists
    if cursor.fetchone():
        return


    valid_referrer = None


    if referred_by and referred_by != user_id:

        cursor.execute(
            "SELECT user_id FROM users WHERE user_id=?",
            (referred_by,)
        )

        if cursor.fetchone():

            valid_referrer = referred_by


    cursor.execute(
        """
        INSERT INTO users
        (
            user_id,
            username,
            referred_by
        )
        VALUES (?, ?, ?)
        """,
        (
            user_id,
            username,
            valid_referrer
        )
    )


    # Referral count
    if valid_referrer:

        cursor.execute(
            """
            UPDATE users
            SET referrals = referrals + 1
            WHERE user_id=?
            """,
            (valid_referrer,)
        )


        cursor.execute(
            """
            UPDATE users
            SET unlocked = 1
            WHERE user_id=?
            AND referrals >= ?
            """,
            (
                valid_referrer,
                REQUIRED_REFERRALS
            )
        )


    db.commit()


def get_referrals(user_id):

    cursor.execute(
        """
        SELECT referrals
        FROM users
        WHERE user_id=?
        """,
        (user_id,)
    )

    result = cursor.fetchone()

    return result[0] if result else 0


# =========================================================
# APK FUNCTIONS
# =========================================================

def save_apk(file_id):

    cursor.execute(
        """
        INSERT OR REPLACE INTO settings
        (key, value)
        VALUES ('apk_file_id', ?)
        """,
        (file_id,)
    )

    db.commit()


def get_apk():

    cursor.execute(
        """
        SELECT value
        FROM settings
        WHERE key='apk_file_id'
        """
    )

    result = cursor.fetchone()

    return result[0] if result else None


# =========================================================
# CHANNEL CHECK
# =========================================================

async def is_member(
    bot,
    user_id
):

    try:

        member = await bot.get_chat_member(
            PRIVATE_CHANNEL_ID,
            user_id
        )

        return member.status in (
            "member",
            "administrator",
            "creator"
        )

    except Exception as e:

        logging.error(
            f"Channel check error: {e}"
        )

        return False


# =========================================================
# MAIN MENU
# =========================================================

def main_menu():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "📥 Get Panel",
                callback_data="get_panel"
            )
        ],

        [
            InlineKeyboardButton(
                "👥 My Referral",
                callback_data="referral"
            ),

            InlineKeyboardButton(
                "🔗 My Referral Link",
                callback_data="link"
            )
        ],

        [
            InlineKeyboardButton(
                "🎮 Free Fire",
                callback_data="free_fire"
            )
        ],

        [
            InlineKeyboardButton(
                "📊 My Stats",
                callback_data="stats"
            )
        ],

        [
            InlineKeyboardButton(
                "📢 Channel",
                url=CHANNEL_LINK
            )
        ],

        [
            InlineKeyboardButton(
                "ℹ️ Help",
                callback_data="help"
            )
        ]

    ])


# =========================================================
# START
# =========================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user

    referred_by = None


    if context.args:

        try:

            referred_by = int(
                context.args[0]
            )

        except ValueError:

            referred_by = None


    add_user(
        user.id,
        user.username or "",
        referred_by
    )


    joined = await is_member(
        context.bot,
        user.id
    )


    if not joined:

        keyboard = [

            [
                InlineKeyboardButton(
                    "📢 Join Channel",
                    url=CHANNEL_LINK
                )
            ],

            [
                InlineKeyboardButton(
                    "✅ Verify Join",
                    callback_data="verify"
                )
            ]

        ]


        await update.message.reply_text(

            "🔒 আগে আমাদের Channel-এ Join করুন।\n\n"
            "Join করার পরে Verify চাপুন।",

            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

        return


    await update.message.reply_text(

        "🏠 Welcome!\n\n"
        "নিচের Menu থেকে একটি অপশন নির্বাচন করুন।",

        reply_markup=main_menu()
    )


# =========================================================
# CALLBACK
# =========================================================

async def callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    await query.answer()

    user_id = query.from_user.id


    # -----------------------------------------------------
    # VERIFY
    # -----------------------------------------------------

    if query.data == "verify":

        joined = await is_member(
            context.bot,
            user_id
        )


        if not joined:

            await query.edit_message_text(

                "❌ এখনো Channel Join করা হয়নি।\n\n"
                "আগে Channel-এ Join করুন।",

                reply_markup=InlineKeyboardMarkup([

                    [
                        InlineKeyboardButton(
                            "📢 Join Channel",
                            url=CHANNEL_LINK
                        )
                    ],

                    [
                        InlineKeyboardButton(
                            "🔄 Verify Again",
                            callback_data="verify"
                        )
                    ]

                ])
            )

            return


        await query.edit_message_text(

            "✅ Channel Join Verified!\n\n"
            "🏠 Main Menu",

            reply_markup=main_menu()
        )

        return


    # -----------------------------------------------------
    # BACK
    # -----------------------------------------------------

    if query.data == "back":

        await query.edit_message_text(

            "🏠 Main Menu",

            reply_markup=main_menu()
        )

        return


    # -----------------------------------------------------
    # REFERRAL
    # -----------------------------------------------------

    if query.data == "referral":

        count = get_referrals(user_id)


        await query.edit_message_text(

            f"👥 My Referral\n\n"
            f"Referral: {count}/{REQUIRED_REFERRALS}\n\n"
            f"আর {max(0, REQUIRED_REFERRALS-count)} "
            f"জন লাগবে।",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "🔙 Back",
                        callback_data="back"
                    )
                ]

            ])
        )

        return


    # -----------------------------------------------------
    # REFERRAL LINK
    # -----------------------------------------------------

    if query.data == "link":

        bot = await context.bot.get_me()


        referral_link = (
            f"https://t.me/"
            f"{bot.username}"
            f"?start={user_id}"
        )


        count = get_referrals(user_id)


        await query.edit_message_text(

            f"🔗 My Referral Link\n\n"
            f"{referral_link}\n\n"
            f"👥 Referral: "
            f"{count}/{REQUIRED_REFERRALS}",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "🔙 Back",
                        callback_data="back"
                    )
                ]

            ])
        )

        return


    # -----------------------------------------------------
    # GET PANEL
    # -----------------------------------------------------

    if query.data == "get_panel":

        count = get_referrals(user_id)


        if count < REQUIRED_REFERRALS:

            await query.edit_message_text(

                f"🔒 Panel Locked\n\n"
                f"👥 Referral: "
                f"{count}/{REQUIRED_REFERRALS}\n\n"
                f"আর {REQUIRED_REFERRALS-count} "
                f"জন referral লাগবে।",

                reply_markup=InlineKeyboardMarkup([

                    [
                        InlineKeyboardButton(
                            "🔗 Referral Link",
                            callback_data="link"
                        )
                    ],

                    [
                        InlineKeyboardButton(
                            "🔙 Back",
                            callback_data="back"
                        )
                    ]

                ])
            )

            return


        apk = get_apk()


        if not apk:

            await query.edit_message_text(

                "⚠️ Admin এখনো Panel APK সেট করেনি।",

                reply_markup=InlineKeyboardMarkup([

                    [
                        InlineKeyboardButton(
                            "🔙 Back",
                            callback_data="back"
                        )
                    ]

                ])
            )

            return


        await context.bot.send_document(

            chat_id=user_id,

            document=apk,

            caption=(
                "🎉 5 Referral Complete!\n\n"
                "📥 আপনার Panel APK"
            )

        )

        return


    # -----------------------------------------------------
    # FREE FIRE
    # -----------------------------------------------------

    if query.data == "free_fire":

        await query.edit_message_text(

            "🎮 Free Fire\n\n"
            "Free Fire সম্পর্কিত বৈধ তথ্য ও feature।",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "🔙 Back",
                        callback_data="back"
                    )
                ]

            ])
        )

        return


    # -----------------------------------------------------
    # STATS
    # -----------------------------------------------------

    if query.data == "stats":

        count = get_referrals(user_id)


        status = (

            "✅ Unlocked"

            if count >= REQUIRED_REFERRALS

            else "🔒 Locked"

        )


        await query.edit_message_text(

            f"📊 My Stats\n\n"
            f"🆔 User ID: {user_id}\n"
            f"👥 Referral: "
            f"{count}/{REQUIRED_REFERRALS}\n"
            f"📥 Panel: {status}",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "🔙 Back",
                        callback_data="back"
                    )
                ]

            ])
        )

        return


    # -----------------------------------------------------
    # HELP
    # -----------------------------------------------------

    if query.data == "help":

        await query.edit_message_text(

            "ℹ️ Help\n\n"
            "1️⃣ Channel Join করুন\n"
            "2️⃣ Verify করুন\n"
            "3️⃣ Referral Link নিন\n"
            "4️⃣ ৫ জন নতুন User-কে Start করান\n"
            "5️⃣ ৫ Referral হলে Panel Unlock হবে।",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "🔙 Back",
                        callback_data="back"
                    )
                ]

            ])
        )


# =========================================================
# ADMIN APK COMMAND
# =========================================================

async def apk_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id


    # Only 3 admins
    if user_id not in ADMIN_IDS:

        await update.message.reply_text(
            "❌ Admin only."
        )

        return


    context.user_data[
        "waiting_for_apk"
    ] = True


    await update.message.reply_text(

        "📥 এখন APK file হিসেবে পাঠাও।\n\n"
        "APK পাঠালেই Bot সেট করে রাখবে।"

    )


# =========================================================
# RECEIVE APK
# =========================================================

async def receive_apk(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id


    # Only 3 admins
    if user_id not in ADMIN_IDS:
        return


    if not context.user_data.get(
        "waiting_for_apk",
        False
    ):
        return


    if not update.message.document:
        return


    file_id = update.message.document.file_id


    save_apk(file_id)


    context.user_data[
        "waiting_for_apk"
    ] = False


    await update.message.reply_text(

        "✅ Panel APK Successfully Saved!\n\n"
        "এখন ৫ referral পূর্ণ হলে "
        "user APK পাবে।"

    )


# =========================================================
# MAIN
# =========================================================

def main():

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .build()
    )


    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )


    app.add_handler(
        CommandHandler(
            "apk",
            apk_command
        )
    )


    app.add_handler(
        CallbackQueryHandler(
            callback
        )
    )


    app.add_handler(
        MessageHandler(
            filters.Document.ALL,
            receive_apk
        )
    )


    print("BOT STARTED")


    app.run_polling()


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()
