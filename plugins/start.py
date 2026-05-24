import asyncio
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from database.mongo import get_post_by_id, get_link
from database.users import add_user, is_banned, get_total_users
from utils.helpers import check_force_sub, auto_delete
from config import POST_CHANNEL_LINK, REQUEST_CHANNEL_LINK, SUPPORT_LINK, SUPPORT_NAME, ADMIN_IDS


@Client.on_message(filters.command("start") & filters.private)
async def start(client: Client, message: Message):
    user = message.from_user

    if await is_banned(user.id):
        await message.reply("❌ You are banned from using this bot.")
        return

    await add_user(user.id, user.username)

    not_joined = await check_force_sub(client, user.id)
    if not_joined:
        bot_info = await client.get_me()
        buttons  = [
            [InlineKeyboardButton(f"📢 Join {ch['name']}", url=ch["link"])]
            for ch in not_joined
        ]
        buttons.append([InlineKeyboardButton(
            "✅ I Joined — Try Again",
            url=f"https://t.me/{bot_info.username}?start=check"
        )])
        msg = await message.reply(
            "⚠️ **Please join our channel(s) to use this bot:**\n\n"
            + "\n".join(f"• [{ch['name']}]({ch['link']})" for ch in not_joined),
            reply_markup=InlineKeyboardMarkup(buttons),
            disable_web_page_preview=True
        )
        asyncio.create_task(auto_delete(msg, 120))
        return

    args = message.text.split()
    if len(args) > 1 and args[1].startswith("post_"):
        post_id = args[1][5:]
        post    = await get_post_by_id(post_id)
        if post:
            ch_link  = await get_link("post", POST_CHANNEL_LINK)
            req_link = await get_link("request", REQUEST_CHANNEL_LINK)
            if post.get("image"):
                msg = await message.reply_photo(
                    photo=post["image"],
                    caption=post["caption"],
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📥 Download", url=post["shortlink"]),
                         InlineKeyboardButton("📢 Channel",  url=ch_link)],
                        [InlineKeyboardButton("📩 Request More", url=req_link)]
                    ])
                )
            else:
                msg = await message.reply(
                    post["caption"],
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📥 Download", url=post["shortlink"]),
                         InlineKeyboardButton("📢 Channel",  url=ch_link)],
                        [InlineKeyboardButton("📩 Request More", url=req_link)]
                    ])
                )
            asyncio.create_task(auto_delete(msg))
            return
        else:
            await message.reply("❌ This post no longer exists.")
            return

    ch_link      = await get_link("post", POST_CHANNEL_LINK)
    req_link     = await get_link("request", REQUEST_CHANNEL_LINK)
    support_link = await get_link("support", SUPPORT_LINK)

    row1 = [InlineKeyboardButton("🔍 Search", switch_inline_query_current_chat="")]
    if req_link:
        row1.append(InlineKeyboardButton("📩 Request", url=req_link))

    row2 = []
    if ch_link:
        row2.append(InlineKeyboardButton("📢 Movies Channel", url=ch_link))
    if support_link:
        row2.append(InlineKeyboardButton(f"💬 {SUPPORT_NAME}", url=support_link))

    row3 = [
        InlineKeyboardButton("🇮🇳 Malayalam", switch_inline_query_current_chat="Malayalam"),
        InlineKeyboardButton("🟠 Hindi", switch_inline_query_current_chat="Hindi"),
    ]
    row4 = [
        InlineKeyboardButton("🔞 18+", switch_inline_query_current_chat="18+"),
    ]

    buttons = [row1]
    if row2:
        buttons.append(row2)
    buttons.append(row3)
    buttons.append(row4)

    await message.reply(
        f"👋 Hello **{user.first_name}**!\n\n"
        f"🎬 I can help you find Movies & Web Series.\n\n"
        f"🔍 **Search** — Just type any movie name\n"
        f"📩 **Request** — Ask for a specific movie\n"
        f"🎬 **/imdb** — Get IMDB info for any title\n\n"
        f"Just send a movie name to get started! 🍿",
        reply_markup=InlineKeyboardMarkup(buttons)
    )


@Client.on_message(filters.command("stats") & filters.private)
async def stats(client: Client, message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    from database.requests import requests_col
    from database.mongo import posts_col
    total_users    = await get_total_users()
    total_posts    = await posts_col.count_documents({})
    total_requests = await requests_col.count_documents({})
    await message.reply(
        f"📊 **Bot Statistics**\n\n"
        f"👥 Total Users: `{total_users}`\n"
        f"🎬 Total Posts: `{total_posts}`\n"
        f"📩 Total Requests: `{total_requests}`"
    )
