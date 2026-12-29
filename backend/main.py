import os
import time
import logging
from collections import OrderedDict
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from utils.config import settings

logger = logging.getLogger("sarva_ai.main")

from routes.health_routes import router as health_router
from routes.session_routes import router as session_router
from routes.chat_routes import router as chat_router
from routes.message_routes import router as message_router
from routes.file_routes import router as file_router
from routes.user_routes import router as user_router
from routes.auth_routes import router as auth_router
from routes.feedback_routes import router as feedback_router
from routes.share_routes import router as share_router
from routes.org_routes import router as org_router
from routes.demo_routes import router as demo_router


app = FastAPI(
    title="SARVA AI API",
    version="1.0.0"
)

# Rate Limiting Middleware (Redis when REDIS_URL is set, bounded in-memory LRU fallback)
RATE_LIMIT_CALLS = 200  # 200 requests
RATE_LIMIT_WINDOW = 60  # per 60 seconds
MAX_IN_MEMORY_CLIENTS = 10000
rate_limit_records: OrderedDict[str, list[float]] = OrderedDict()
_redis_client = None

if settings.REDIS_URL:
    try:
        import redis.asyncio as aioredis
        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    except Exception as exc:
        logger.warning("Redis unavailable, falling back to in-memory rate limiter: %s", exc)


async def _is_rate_limited(client_ip: str, now: float) -> bool:
    if _redis_client is not None:
        try:
            key = f"rl:{client_ip}"
            count = await _redis_client.incr(key)
            if count == 1:
                await _redis_client.expire(key, RATE_LIMIT_WINDOW)
            return count > RATE_LIMIT_CALLS
        except Exception as exc:
            logger.warning("Redis rate-limit check failed, using in-memory fallback: %s", exc)

    timestamps = [ts for ts in rate_limit_records.get(client_ip, []) if now - ts < RATE_LIMIT_WINDOW]
    if len(timestamps) >= RATE_LIMIT_CALLS:
        rate_limit_records[client_ip] = timestamps
        rate_limit_records.move_to_end(client_ip)
        return True

    timestamps.append(now)
    rate_limit_records[client_ip] = timestamps
    rate_limit_records.move_to_end(client_ip)
    if len(rate_limit_records) > MAX_IN_MEMORY_CLIENTS:
        rate_limit_records.popitem(last=False)
    return False


@app.middleware("http")
async def rate_limiter(request: Request, call_next):
    # Exclude OPTIONS requests, health checks, and uploads from rate limiting
    if request.method == "OPTIONS" or request.url.path.endswith("/health") or request.url.path.startswith("/uploads"):
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    if await _is_rate_limited(client_ip, time.time()):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please slow down."}
        )

    return await call_next(request)

# CORS configuration loading origins dynamically
FRONTEND_URL = os.getenv("FRONTEND_URL")

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://sarva-ai-one.vercel.app",
]

if FRONTEND_URL:
    origins.append(FRONTEND_URL)

origins = list(set(origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory if not present
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount static files for file uploads
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Include Routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(session_router)
app.include_router(chat_router)
app.include_router(message_router)
app.include_router(file_router)
app.include_router(user_router)
app.include_router(feedback_router)
app.include_router(share_router)
app.include_router(org_router)
app.include_router(demo_router)

try:
    from mcp_server import mcp as sarva_mcp
    app.mount("/mcp", sarva_mcp.http_app())
except ImportError:
    logger.info("fastmcp not installed; /mcp endpoint disabled.")


@app.on_event("startup")
async def startup_event():
    from database.db_init import init_db_indexes
    await init_db_indexes()


@app.get("/")
async def root():
    return {
        "message": "SARVA AI Backend Running 🚀",
        "features": ["Chat", "Sessions", "File Analysis", "Static Uploads", "User Statistics"]
    }

