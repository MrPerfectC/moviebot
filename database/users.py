from datetime import datetime
from database.mongo import users_col


async def add_user(user_id: int, username: str = None):
    existing = await users_col.find_one({"user_id": user_id})
    if not existing:
        await users_col.insert_one({
            "user_id":  user_id,
            "username": username,
            "joined":   datetime.utcnow(),
            "banned":   False,
            "clicks":   0
        })


async def get_all_users() -> list:
    return await users_col.find({"banned": False}).to_list(length=None)


async def get_total_users() -> int:
    return await users_col.count_documents({})


async def is_banned(user_id: int) -> bool:
    try:
        user = await users_col.find_one({"user_id": user_id})
        return user.get("banned", False) if user else False
    except Exception:
        return False


async def ban_user(user_id: int):
    await users_col.update_one(
        {"user_id": user_id},
        {"$set": {"banned": True}},
        upsert=True
    )


async def unban_user(user_id: int):
    await users_col.update_one(
        {"user_id": user_id},
        {"$set": {"banned": False}}
    )


async def increment_clicks(user_id: int):
    await users_col.update_one(
        {"user_id": user_id},
        {"$inc": {"clicks": 1}}
    )
