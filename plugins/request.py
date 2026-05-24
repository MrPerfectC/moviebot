from datetime import date
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from database.requests import add_request, get_today_count
from database.users import is_banned
from database.mongo import get_link
from config import REQUEST_CHANNEL, REQUEST_CHANNEL_LINK, MAX_REQUESTS_PER_DAY


@Client.on_message(filters.command("request") & filters.private)
async def request_movie(client: Client, message: Message):
    user = message.from_user

    if await is_banned(user.id):
        await message.reply("❌ You are banned.")
        return

    args = message.text.split(None, 1)
    if len(args) < 2:
        await message.reply(
            "📩 **How to Request a Movie:**\n\n"
            "`/request <movie name>`\n\n"
            "Examples:\n"
            "`/request Manjummel Boys Malayalam`\n"
            "`/request Leo Tamil 2023`\n"
            "`/request Mirzapur Season 3 Hindi`\n\n"
            f"⚠️ Max **{MAX_REQUESTS_PER_DAY}** requests per day."
        )
        return

    # Daily limit check
    today_count = await get_today_count(user.id)
    if today_count >= MAX_REQUESTS_PER_DAY:
        await message.reply(
            f"⏳ You've reached your daily limit of **{MAX_REQUESTS_PER_DAY}** requests.\n"
            "Please try again tomorrow!"
        )
        return

    movie_name = args[1].strip()

    # Save to DB
    await add_request(user.id, user.username or user.first_name, movie_name)

    # Forward to request channel
    if REQUEST_CHANNEL:
        try:
            req_text = (
                f"📩 **New Request**\n\n"
                f"🎬 **Title:** {movie_name}\n"
                f"👤 **From:** [{user.first_name}](tg://user?id={user.id})\n"
                f"🆔 **User ID:** `{user.id}`\n"
                f"📅 **Date:** {date.today().strftime('%d %b %Y')}"
            )
            await client.send_message(REQUEST_CHANNEL, req_text)
        except Exception:
            pass  # Don't fail if channel message fails

    remaining = MAX_REQUESTS_PER_DAY - today_count - 1
    req_link  = await get_link("request", REQUEST_CHANNEL_LINK)
    btn       = InlineKeyboardMarkup([[
        InlineKeyboardButton("📢 Request Channel", url=req_link)
    ]])

    await message.reply(
        f"✅ **Request Sent!**\n\n"
        f"🎬 **{movie_name}**\n\n"
        f"📩 Forwarded to our team.\n"
        f"You have **{remaining}** request(s) left today.",
        reply_markup=btn
    )
