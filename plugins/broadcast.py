import asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from database.users import get_all_users
from config import ADMIN_IDS


@Client.on_message(filters.command("broadcast") & filters.private)
async def broadcast(client: Client, message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.reply("❌ Not authorized.")
        return
    if not message.reply_to_message:
        await message.reply("⚠️ Reply to a message to broadcast it.\n\nExample: Reply to a photo and send /broadcast")
        return

    users      = await get_all_users()
    total      = len(users)
    success    = 0
    failed     = 0
    status_msg = await message.reply(f"📤 Broadcasting to {total} users...")

    for user in users:
        try:
            await message.reply_to_message.copy(user["user_id"])
            success += 1
        except Exception:
            failed += 1
        # Flood control — wait 50ms between each message
        await asyncio.sleep(0.05)

    await status_msg.edit(
        f"✅ **Broadcast Complete!**\n\n"
        f"📨 Sent: `{success}`\n"
        f"❌ Failed: `{failed}`\n"
        f"👥 Total: `{total}`"
    )
