from pyrogram import Client, filters
from pyrogram.types import Message
from database.mongo import add_post, delete_post, set_link
from database.users import ban_user, unban_user
from utils.shortlink import generate_shortlink
from config import ADMIN_IDS


def admin_only(func):
    async def wrapper(client, message):
        if message.from_user.id not in ADMIN_IDS:
            await message.reply("❌ You are not authorized.")
            return
        return await func(client, message)
    wrapper.__name__ = func.__name__
    return wrapper


@Client.on_message(filters.command("add") & filters.private)
@admin_only
async def add_post_cmd(client: Client, message: Message):
    """
    /add
    Title: Movie Name
    Caption: Short description here
    Image: https://image-url.jpg
    Link: https://download-link.com
    """
    try:
        lines = message.text.strip().split("\n")
        data  = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                data[k.strip().lower()] = v.strip()
        title   = data["title"]
        caption = data["caption"]
        image   = data.get("image", "")
        link    = data["link"]
        if not title or not link:
            raise ValueError
    except Exception:
        await message.reply(
            "⚠️ Wrong format. Use:\n"
            "```\n/add\nTitle: ...\nCaption: ...\nImage: https://...\nLink: https://...\n```"
        )
        return

    shortlink = await generate_shortlink(link)
    post_id   = await add_post(title, caption, image, shortlink)
    bot       = await client.get_me()
    deep_link = f"https://t.me/{bot.username}?start=post_{post_id}"
    await message.reply(
        f"✅ **Post added!**\n\n"
        f"🎬 **Title:** {title}\n"
        f"🔗 **Deep Link:** `{deep_link}`"
    )


@Client.on_message(filters.command("del") & filters.private)
@admin_only
async def del_post_cmd(client: Client, message: Message):
    """Usage: /del <post_id>"""
    args = message.text.split()
    if len(args) < 2:
        await message.reply("Usage: `/del <post_id>`")
        return
    success = await delete_post(args[1])
    if success:
        await message.reply("🗑️ Post deleted successfully.")
    else:
        await message.reply("❌ Post not found. Check the ID.")


@Client.on_message(filters.command("ban") & filters.private)
@admin_only
async def ban_cmd(client: Client, message: Message):
    """Usage: /ban <user_id>"""
    args = message.text.split()
    if len(args) < 2:
        await message.reply("Usage: `/ban <user_id>`")
        return
    await ban_user(int(args[1]))
    await message.reply(f"🚫 User `{args[1]}` has been banned.")


@Client.on_message(filters.command("unban") & filters.private)
@admin_only
async def unban_cmd(client: Client, message: Message):
    """Usage: /unban <user_id>"""
    args = message.text.split()
    if len(args) < 2:
        await message.reply("Usage: `/unban <user_id>`")
        return
    await unban_user(int(args[1]))
    await message.reply(f"✅ User `{args[1]}` has been unbanned.")


@Client.on_message(filters.command("setlink") & filters.private)
@admin_only
async def setlink_cmd(client: Client, message: Message):
    """
    Update any channel link live without restarting.
    Usage: /setlink <key> <url>
    Keys: post, request, support, force1, force2
    Example: /setlink post https://t.me/mychannel
    """
    args = message.text.split()
    if len(args) < 3:
        await message.reply(
            "Usage: `/setlink <key> <url>`\n\n"
            "Keys: `post`, `request`, `support`, `force1`, `force2`\n\n"
            "Example:\n`/setlink post https://t.me/mychannel`"
        )
        return
    valid_keys = ["post", "request", "support", "force1", "force2"]
    key = args[1].lower()
    url = args[2]
    if key not in valid_keys:
        await message.reply(f"❌ Invalid key. Use one of: {', '.join(valid_keys)}")
        return
    await set_link(key, url)
    await message.reply(f"✅ **{key}** link updated to:\n`{url}`")
