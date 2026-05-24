import asyncio
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from database.mongo import add_post, get_link
from database.users import is_banned
from utils.imdb_fetch import fetch_imdb, search_imdb_multi, build_caption, LANG_FLAGS
from utils.shortlink import generate_shortlink
from utils.helpers import auto_delete
from config import ADMIN_IDS, POST_CHANNEL, POST_CHANNEL_LINK, REQUEST_CHANNEL_LINK


def _lang_buttons(imdb_id: str) -> list:
    """Build language selection + confirm/cancel buttons."""
    return [
        [
            InlineKeyboardButton("🇮🇳 Malayalam", callback_data=f"lang|malayalam|{imdb_id}"),
            InlineKeyboardButton("🔴 Tamil",       callback_data=f"lang|tamil|{imdb_id}"),
            InlineKeyboardButton("🟠 Hindi",       callback_data=f"lang|hindi|{imdb_id}"),
        ],
        [
            InlineKeyboardButton("🟡 Telugu",      callback_data=f"lang|telugu|{imdb_id}"),
            InlineKeyboardButton("🟢 Kannada",     callback_data=f"lang|kannada|{imdb_id}"),
            InlineKeyboardButton("🔵 English",     callback_data=f"lang|english|{imdb_id}"),
        ],
        [InlineKeyboardButton("🌐 Multi Audio",    callback_data=f"lang|multi|{imdb_id}")],
        [InlineKeyboardButton("✅ Confirm & Post to Channel", callback_data=f"confirmpost|{imdb_id}")],
        [InlineKeyboardButton("❌ Cancel",          callback_data="cancelpost")],
    ]


@Client.on_message(filters.command("imdb") & filters.private)
async def imdb_search(client: Client, message: Message):
    if await is_banned(message.from_user.id):
        return
    args = message.text.split(None, 1)
    if len(args) < 2:
        await message.reply(
            "🎬 **IMDB Search**\n\n"
            "Usage: `/imdb <movie or series name>`\n\n"
            "Examples:\n`/imdb Manjummel Boys`\n`/imdb Mirzapur`"
        )
        return
    ch_link  = await get_link("post", POST_CHANNEL_LINK)
    req_link = await get_link("request", REQUEST_CHANNEL_LINK)
    wait     = await message.reply("🔍 Searching IMDB...")
    info     = await fetch_imdb(args[1].strip())
    if not info:
        suggestions = await search_imdb_multi(args[1].strip())
        if suggestions:
            text = "❌ Exact match not found. Did you mean?\n\n"
            for s in suggestions:
                text += f"• **{s['Title']}** ({s['Year']}) — `{s['Type']}`\n"
            text += "\nTry: `/imdb <exact title>`"
            await wait.edit(text)
        else:
            await wait.edit(f"❌ **'{args[1]}'** not found on IMDB.")
        return
    caption = build_caption(info, post_channel_link=ch_link, request_link=req_link)
    btn     = InlineKeyboardMarkup([[
        InlineKeyboardButton("🎬 IMDB Page", url=f"https://www.imdb.com/title/{info['imdb_id']}"),
        InlineKeyboardButton("📩 Request",   url=req_link),
    ]])
    await wait.delete()
    poster = info.get("poster", "")
    if poster and poster != "N/A":
        msg = await message.reply_photo(photo=poster, caption=caption, reply_markup=btn)
    else:
        msg = await message.reply(caption, reply_markup=btn)
    asyncio.create_task(auto_delete(msg))


@Client.on_message(filters.command("addimdb") & filters.private)
async def add_imdb_post(client: Client, message: Message):
    """
    /addimdb
    Title: Movie Name
    Lang: Malayalam
    Link: https://your-link.com
    Year: 2024  (optional)
    """
    if message.from_user.id not in ADMIN_IDS:
        await message.reply("❌ Not authorized.")
        return
    try:
        lines = message.text.strip().split("\n")
        data  = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                data[k.strip().lower()] = v.strip()
        title = data.get("title", "").strip()
        lang  = data.get("lang", "").strip()
        link  = data.get("link", "").strip()
        year  = data.get("year", "").strip() or None
        if not title or not link:
            raise ValueError
    except Exception:
        await message.reply(
            "⚠️ Wrong format. Use:\n"
            "```\n/addimdb\nTitle: Movie Name\nLang: Malayalam\nLink: https://...\nYear: 2024\n```"
        )
        return

    wait = await message.reply("🔍 Fetching IMDB data...")
    info = await fetch_imdb(title, year)
    if not info:
        await wait.edit(f"❌ Could not find **{title}** on IMDB. Check spelling or add Year.")
        return

    ch_link   = await get_link("post", POST_CHANNEL_LINK)
    req_link  = await get_link("request", REQUEST_CHANNEL_LINK)
    shortlink = await generate_shortlink(link)
    caption   = build_caption(info, lang_tag=lang, post_channel_link=ch_link, request_link=req_link)
    imdb_id   = info["imdb_id"]

    if not hasattr(client, "pending_posts"):
        client.pending_posts = {}
    client.pending_posts[imdb_id] = {"info": info, "lang": lang, "shortlink": shortlink}

    await wait.delete()
    poster = info.get("poster", "")
    preview = f"**📋 Preview — confirm before posting:**\n\n{caption}\n\n👆 Select language then Confirm"

    if poster and poster != "N/A":
        await message.reply_photo(photo=poster, caption=preview,
                                  reply_markup=InlineKeyboardMarkup(_lang_buttons(imdb_id)))
    else:
        await message.reply(preview, reply_markup=InlineKeyboardMarkup(_lang_buttons(imdb_id)))


@Client.on_callback_query(filters.regex(r"^lang\|"))
async def update_lang_tag(client: Client, callback_query: CallbackQuery):
    _, lang, imdb_id = callback_query.data.split("|")
    pending = getattr(client, "pending_posts", {})
    if imdb_id not in pending:
        await callback_query.answer("⚠️ Session expired. Use /addimdb again.", show_alert=True)
        return
    pending[imdb_id]["lang"] = lang
    await callback_query.answer(f"✅ Language set to {lang.title()}")
    info     = pending[imdb_id]["info"]
    ch_link  = await get_link("post", POST_CHANNEL_LINK)
    req_link = await get_link("request", REQUEST_CHANNEL_LINK)
    caption  = build_caption(info, lang_tag=lang, post_channel_link=ch_link, request_link=req_link)
    try:
        await callback_query.message.edit_caption(
            f"**📋 Preview ({lang.title()} selected):**\n\n{caption}\n\n👆 Click Confirm & Post",
            reply_markup=InlineKeyboardMarkup(_lang_buttons(imdb_id))
        )
    except Exception:
        pass


@Client.on_callback_query(filters.regex(r"^confirmpost\|"))
async def confirm_and_post(client: Client, callback_query: CallbackQuery):
    imdb_id = callback_query.data.split("|")[1]
    pending = getattr(client, "pending_posts", {})
    if imdb_id not in pending:
        await callback_query.answer("⚠️ Session expired. Use /addimdb again.", show_alert=True)
        return
    info      = pending[imdb_id]["info"]
    lang      = pending[imdb_id]["lang"]
    shortlink = pending[imdb_id]["shortlink"]
    ch_link   = await get_link("post", POST_CHANNEL_LINK)
    req_link  = await get_link("request", REQUEST_CHANNEL_LINK)
    caption   = build_caption(info, lang_tag=lang, post_channel_link=ch_link, request_link=req_link)
    poster    = info.get("poster", "") or ""
    post_id   = await add_post(info["title"], caption, poster, shortlink)
    bot       = await client.get_me()
    deep_url  = f"https://t.me/{bot.username}?start=post_{post_id}"
    channel_btn = InlineKeyboardMarkup([
        [InlineKeyboardButton("📥 Download", url=shortlink),
         InlineKeyboardButton("🤖 Get via Bot", url=deep_url)],
        [InlineKeyboardButton("📩 Request More", url=req_link)]
    ])
    if POST_CHANNEL:
        try:
            if poster and poster != "N/A":
                await client.send_photo(chat_id=POST_CHANNEL, photo=poster,
                                        caption=caption, reply_markup=channel_btn)
            else:
                await client.send_message(chat_id=POST_CHANNEL, text=caption,
                                          reply_markup=channel_btn)
        except Exception as e:
            await callback_query.message.reply(f"⚠️ Could not post to channel: {e}")
    del pending[imdb_id]
    await callback_query.message.edit_caption(
        f"✅ **Posted Successfully!**\n\n"
        f"🎬 **{info['title']}** ({info['year']})\n"
        f"🏷 Language: {lang.title() if lang else 'Not set'}\n"
        f"📢 Posted to channel\n\n"
        f"🔗 Deep link:\n`{deep_url}`"
    )
    await callback_query.answer("✅ Done!")


@Client.on_callback_query(filters.regex(r"^cancelpost$"))
async def cancel_post(client: Client, callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("❌ Cancelled.", show_alert=True)
