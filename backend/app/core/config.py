import os
import secrets

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./datavision.db")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", str(60 * 24)))
# Without JWT_SECRET a random key is used: fine for local development, but logins end on every restart.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(32)

APP_ENV = os.getenv("APP_ENV", "development")
RATE_LIMIT_DISABLED = os.getenv("RATE_LIMIT_DISABLED") == "1"
TRUSTED_PROXY = os.getenv("TRUSTED_PROXY") == "1"
if APP_ENV == "production" and not os.getenv("JWT_SECRET"):
    raise RuntimeError("JWT_SECRET must be set in production")
DEFAULT_PLAN = os.getenv("DEFAULT_PLAN", "free")  # for local development you may set e.g. business
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
