from pyrogram import Client, filters
from pyrogram.types import Message
from cachetools import TTLCache

# Allow max 5 messages per 10 seconds per user
_cache: TTLCache = TTLCache(maxsize=10000, ttl=10)


def rate_limit(max_calls: int = 5):
    """
    Decorator to rate-limit any handler.
    Usage:
        @Client.on_message(...)
        @rate_limit(max_calls=3)
        async def my_handler(client, message):
            ...
    """
    def decorator(func):
        async def wrapper(client: Client, message: Message):
            user_id = message.from_user.id
            count   = _cache.get(user_id, 0)
            if count >= max_calls:
                await message.reply(
                    "⏳ You're sending messages too fast!\n"
                    "Please wait a few seconds and try again."
                )
                return
            _cache[user_id] = count + 1
            return await func(client, message)
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator
