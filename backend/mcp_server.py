from fastmcp import FastMCP
from database.mongodb import db

mcp = FastMCP("SARVA AI")


@mcp.tool()
async def list_user_sessions(user_id: str, limit: int = 20) -> list[dict]:
    """List recent chat sessions for a given user_id."""
    cursor = db.sessions.find(
        {"user_id": user_id},
        {"_id": 0, "session_id": 1, "title": 1, "updated_at": 1, "pinned": 1},
    ).sort("updated_at", -1).limit(max(1, min(limit, 50)))
    return await cursor.to_list(length=max(1, min(limit, 50)))


@mcp.tool()
async def get_session_messages(user_id: str, session_id: str, limit: int = 50) -> list[dict]:
    """Fetch messages for a specific chat session owned by user_id."""
    cursor = db.messages.find(
        {"user_id": user_id, "session_id": session_id},
        {"_id": 0, "role": 1, "content": 1, "message": 1, "timestamp": 1},
    ).sort("timestamp", 1).limit(max(1, min(limit, 100)))
    return await cursor.to_list(length=max(1, min(limit, 100)))
