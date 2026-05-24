from datetime import datetime, date
from database.mongo import db

requests_col = db["requests"]


async def add_request(user_id: int, username: str, movie_name: str):
    await requests_col.insert_one({
        "user_id":  user_id,
        "username": username,
        "movie":    movie_name,
        "date":     datetime.utcnow(),
        "day":      str(date.today()),
        "status":   "pending"
    })


async def get_today_count(user_id: int) -> int:
    return await requests_col.count_documents({
        "user_id": user_id,
        "day":     str(date.today())
    })


async def get_all_requests(status: str = "pending") -> list:
    return await requests_col.find({"status": status}).to_list(length=None)


async def update_request_status(request_id: str, status: str):
    from bson import ObjectId
    await requests_col.update_one(
        {"_id": ObjectId(request_id)},
        {"$set": {"status": status}}
    )
