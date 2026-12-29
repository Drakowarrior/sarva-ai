import os
from dotenv import load_dotenv

load_dotenv()

class Settings:

    APP_NAME = "SARVA AI"

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    _raw_groq_model = os.getenv("GROQ_MODEL", "").strip()
    if not _raw_groq_model or "qwen" in _raw_groq_model.lower() or "scout" in _raw_groq_model.lower():
        GROQ_MODEL = "openai/gpt-oss-20b"
    else:
        GROQ_MODEL = _raw_groq_model

    _raw_max_tokens = os.getenv("MAX_OUTPUT_TOKENS", "")
    try:
        parsed_tokens = int(_raw_max_tokens) if _raw_max_tokens else 4096
        MAX_OUTPUT_TOKENS = parsed_tokens if (1 <= parsed_tokens <= 32768) else 4096
    except ValueError:
        MAX_OUTPUT_TOKENS = 4096

    MONGO_URI = os.getenv("MONGO_URI")

    DATABASE_NAME = os.getenv("DATABASE_NAME")

    ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
    IS_PROD = ENVIRONMENT in ("production", "prod") or bool(os.getenv("RENDER")) or bool(os.getenv("RENDER_SERVICE_ID")) or bool(os.getenv("VERCEL"))

    _raw_secret = os.getenv("SECRET_KEY", "").strip()
    if IS_PROD and (not _raw_secret or _raw_secret == "super_secret_fallback_key"):
        raise RuntimeError("SECRET_KEY must be set to a secure value in production.")
    SECRET_KEY = _raw_secret or "super_secret_fallback_key"

    REDIS_URL = os.getenv("REDIS_URL", "").strip()
    DAILY_TOKEN_QUOTA = int(os.getenv("DAILY_TOKEN_QUOTA", "100000"))
    INCLUDE_DEMO_TOKEN = os.getenv("INCLUDE_DEMO_TOKEN", "false" if IS_PROD else "true").lower() == "true"

    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
    EMAIL_FROM = os.getenv("EMAIL_FROM", "SARVA AI <onboarding@resend.dev>")

    # SMTP Configuration (Optional: Gmail SMTP or transactional SMTP provider)
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

    _raw_frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
    if _raw_frontend_url:
        FRONTEND_URL = _raw_frontend_url
    elif IS_PROD:
        FRONTEND_URL = "https://sarva-ai-one.vercel.app"
    else:
        FRONTEND_URL = "http://localhost:5173"

settings = Settings()