import asyncio
from pyrogram import Client
from pyrogram.types import Message
from config import AUTO_DELETE_TIME, FORCE_SUB_CHANNELS


async def auto_delete(message: Message, delay: int = AUTO_DELETE_TIME):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


async def check_force_sub(client: Client, user_id: int) -> list:
    not_joined = []
    for ch in FORCE_SUB_CHANNELS:
        try:
            member = await client.get_chat_member(ch["id"], user_id)
            if member.status in ("left", "banned", "kicked"):
                not_joined.append(ch)
        except Exception:
            not_joined.append(ch)
    return not_joined
