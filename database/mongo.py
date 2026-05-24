from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URI
import certifi

client = AsyncIOMotorClient(
    MONGO_URI,
    tlsCAFile=certifi.where(),
    tlsAllowInvalidCertificates=True
)
db        = client["botdb"]
posts_col = db["posts"]
users_col = db["users"]
links_col = db["links"]

async def add_post(title: str, caption: str, image: str, shortlink: str) -> str:
    post = {
        "title":     title.lower(),
        "caption":   caption,
        "image":     image,
        "shortlink": shortlink,
        "views":     0
    }
    result = await posts_col.insert_one(post)
    return str(result.inserted_id)


async def search_posts(query: str, page: int = 1, per_page: int = 5):
    skip    = (page - 1) * per_page
    filter_ = {"title": {"$regex": query, "$options": "i"}}
    total   = await posts_col.count_documents(filter_)
    cursor  = posts_col.find(filter_).skip(skip).limit(per_page)
    results = await cursor.to_list(length=per_page)
    return results, total


async def get_post_by_id(post_id: str):
    from bson import ObjectId
    try:
        oid  = ObjectId(post_id)
        post = await posts_col.find_one({"_id": oid})
        if post:
            await posts_col.update_one({"_id": oid}, {"$inc": {"views": 1}})
        return post
    except Exception:
        return None


async def delete_post(post_id: str) -> bool:
    from bson import ObjectId
    try:
        result = await posts_col.delete_one({"_id": ObjectId(post_id)})
        return result.deleted_count > 0
    except Exception:
        return False


async def set_link(key: str, url: str):
    await links_col.update_one(
        {"key": key},
        {"$set": {"key": key, "url": url}},
        upsert=True
    )


async def get_link(key: str, fallback: str = "") -> str:
    try:
        doc = await links_col.find_one({"key": key})
        return doc["url"] if doc else fallback
    except Exception:
        return fallback
