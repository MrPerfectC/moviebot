import aiohttp
from config import SHORTLINK_API, SHORTLINK_BASE


async def generate_shortlink(long_url: str) -> str:
    if not SHORTLINK_API or not SHORTLINK_BASE:
        return long_url
    try:
        params = {"api": SHORTLINK_API, "url": long_url}
        async with aiohttp.ClientSession() as session:
            async with session.get(
                SHORTLINK_BASE, params=params,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                data = await resp.json()
                return data.get("shortenedUrl", long_url)
    except Exception:
        return long_url
