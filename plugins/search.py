import asyncio
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from database.mongo import search_posts, get_link
from database.users import is_banned
from utils.helpers import auto_delete
from utils.imdb_fetch import fetch_imdb, search_imdb_multi, build_caption
from config import POST_CHANNEL_LINK, REQUEST_CHANNEL_LINK

EXCLUDED_CMDS = [
    "start", "add", "addimdb", "del", "ban", "unban",
    "broadcast", "stats", "imdb", "request", "setlink"
]


@Client.on_message(filters.text & filters.private & ~filters.command(EXCLUDED_CMDS))
async def search(client: Client, message: Message):
    if await is_banned(message.from_user.id):
        await message.reply("❌ You are banned from using this bot.")
        return

    query = message.text.strip()
    if len(query) < 2:
        await message.reply("⚠️ Please enter at least 2 characters to search.")
        return

    ch_link  = await get_link("post", POST_CHANNEL_LINK)
    req_link = await get_link("request", REQUEST_CHANNEL_LINK)

    # STEP 1 — Search database
    results, total = await search_posts(query, page=1)

    if results:
        text    = f"🔍 **Results for:** `{query}` — {total} found\n\n"
        buttons = []
        bot     = await client.get_me()
        for post in results:
            post_id = str(post["_id"])
            title   = post["title"].title()
            views   = post.get("views", 0)
            text   += f"• **{title}** | 👁 {views}\n"
            buttons.append([InlineKeyboardButton(
                f"🎬 {title}",
                url=f"https://t.me/{bot.username}?start=post_{post_id}"
            )])
        if total > 5:
            buttons.append([InlineKeyboardButton(
                "Next Page ➡️", callback_data=f"search|{query}|2"
            )])
        msg = await message.reply(text, reply_markup=InlineKeyboardMarkup(buttons))
        asyncio.create_task(auto_delete(msg))
        return

    # STEP 2 — IMDB smart fallback
    wait = await message.reply("🔍 Not in our database. Checking IMDB...")
    info = await fetch_imdb(query)

    if not info:
        suggestions     = await search_imdb_multi(query)
        suggestion_text = ""
        if suggestions:
            suggestion_text = "\n\n💡 **Did you mean?**\n"
            for s in suggestions:
                suggestion_text += f"• {s['Title']} ({s['Year']})\n"
            suggestion_text += "\nTry typing the exact title."
        btn = InlineKeyboardMarkup([[
            InlineKeyboardButton("📩 Request This Movie", url=req_link),
            InlineKeyboardButton("📢 Our Channel", url=ch_link),
        ]])
        await wait.edit(
            f"😕 **'{query}'** not found in our database or IMDB."
            f"{suggestion_text}\n\n"
            f"You can request it and we'll try to add it soon!",
            reply_markup=btn
        )
        return

    caption = build_caption(info, post_channel_link=ch_link, request_link=req_link)
    notice  = (
        f"📭 **Not in our database yet!**\n"
        f"Here's the IMDB info for **{info['title']}**:\n\n"
    )
    btn = InlineKeyboardMarkup([
        [InlineKeyboardButton("📩 Request This Movie", url=req_link)],
        [
            InlineKeyboardButton("📢 Our Channel", url=ch_link),
            InlineKeyboardButton("🎬 IMDB Page",
                url=f"https://www.imdb.com/title/{info['imdb_id']}")
        ]
    ])
    await wait.delete()
    poster = info.get("poster", "")
    if poster and poster != "N/A":
        msg = await message.reply_photo(photo=poster, caption=notice + caption, reply_markup=btn)
    else:
        msg = await message.reply(notice + caption, reply_markup=btn)
    asyncio.create_task(auto_delete(msg))


@Client.on_callback_query(filters.regex(r"^search\|"))
async def paginate(client: Client, callback_query):
    parts   = callback_query.data.split("|")
    query   = parts[1]
    page    = int(parts[2])
    results, total = await search_posts(query, page=page)
    if not results:
        await callback_query.answer("No more results.", show_alert=True)
        return
    text    = f"🔍 **Results for:** `{query}` (Page {page})\n\n"
    buttons = []
    bot     = await client.get_me()
    for post in results:
        post_id = str(post["_id"])
        title   = post["title"].title()
        text   += f"• **{title}** | 👁 {post.get('views', 0)}\n"
        buttons.append([InlineKeyboardButton(
            f"🎬 {title}",
            url=f"https://t.me/{bot.username}?start=post_{post_id}"
        )])
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"search|{query}|{page-1}"))
    if page * 5 < total:
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"search|{query}|{page+1}"))
    if nav:
        buttons.append(nav)
    await callback_query.message.edit(text, reply_markup=InlineKeyboardMarkup(buttons))
    await callback_query.answer()
