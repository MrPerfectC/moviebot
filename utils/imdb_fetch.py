import aiohttp
from config import OMDB_API_KEY

OMDB_URL = "https://www.omdbapi.com/"

LANG_FLAGS = {
    "malayalam": "🇮🇳 Malayalam",
    "tamil":     "🔴 Tamil",
    "hindi":     "🟠 Hindi",
    "english":   "🔵 English",
    "telugu":    "🟡 Telugu",
    "kannada":   "🟢 Kannada",
    "multi":     "🌐 Multi Audio",
}


async def fetch_imdb(title: str, year: str = None):
    params = {"apikey": OMDB_API_KEY, "t": title, "plot": "full"}
    if year:
        params["y"] = year
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                OMDB_URL, params=params,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                data = await resp.json()
    except Exception:
        return None
    if data.get("Response") == "False":
        return None
    return {
        "title":       data.get("Title", "N/A"),
        "year":        data.get("Year", "N/A"),
        "genre":       data.get("Genre", "N/A"),
        "language":    data.get("Language", "N/A"),
        "director":    data.get("Director", "N/A"),
        "actors":      data.get("Actors", "N/A"),
        "plot":        data.get("Plot", "N/A"),
        "poster":      data.get("Poster", None),
        "imdb_rating": data.get("imdbRating", "N/A"),
        "imdb_id":     data.get("imdbID", ""),
        "type":        data.get("Type", "movie"),
        "runtime":     data.get("Runtime", "N/A"),
        "country":     data.get("Country", "N/A"),
    }


async def search_imdb_multi(query: str) -> list:
    params = {"apikey": OMDB_API_KEY, "s": query}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                OMDB_URL, params=params,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                data = await resp.json()
    except Exception:
        return []
    if data.get("Response") == "False":
        return []
    return data.get("Search", [])[:5]


def build_caption(info: dict, lang_tag: str = None,
                  post_channel_link: str = None, request_link: str = None) -> str:
    lang_label = ""
    if lang_tag:
        lang_label = LANG_FLAGS.get(lang_tag.lower(), f"🎬 {lang_tag.title()}")
    media_type = "🎬 Movie" if info.get("type") == "movie" else "📺 Web Series"
    plot = info.get("plot", "N/A")
    plot_short = plot[:300] + ("..." if len(plot) > 300 else "")
    caption = (
        f"**{info['title']}** ({info['year']})\n"
        f"{'─' * 30}\n"
        f"⭐ **IMDB:** {info['imdb_rating']}/10\n"
        f"🎭 **Genre:** {info['genre']}\n"
        f"🗣 **Language:** {info['language']}\n"
        f"⏱ **Runtime:** {info['runtime']}\n"
        f"🎬 **Director:** {info['director']}\n"
        f"👥 **Cast:** {info['actors']}\n"
        f"🌍 **Country:** {info['country']}\n"
    )
    if lang_label:
        caption += f"🏷 **Tag:** {lang_label}\n"
    caption += (
        f"{'─' * 30}\n"
        f"📖 **Story:**\n{plot_short}\n"
        f"{'─' * 30}\n"
        f"{media_type} | [IMDB ↗](https://www.imdb.com/title/{info['imdb_id']})\n"
    )
    if post_channel_link:
        caption += f"📢 **Channel:** {post_channel_link}\n"
    if request_link:
        caption += f"📩 **Requests:** {request_link}\n"
    return caption
