from datetime import datetime, timezone
from database.mongodb import db
from utils.config import settings


def estimate_tokens(text: str) -> int:
    """Estimate token count (~4 chars per token)."""
    return max(1, len(text or "") // 4)


async def check_daily_quota(user_id: str) -> tuple[bool, int]:
    """Return (allowed, used_tokens) for the user's UTC day."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    record = await db.token_usage.find_one({"user_id": user_id, "date": today})
    used = record.get("tokens", 0) if record else 0
    return used < settings.DAILY_TOKEN_QUOTA, used


async def record_token_usage(user_id: str, tokens: int) -> None:
    """Increment the user's daily token usage counter in MongoDB."""
    if tokens <= 0:
        return
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    await db.token_usage.update_one(
        {"user_id": user_id, "date": today},
        {"$inc": {"tokens": tokens}, "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
