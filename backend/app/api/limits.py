"""Rate-limit dependencies. Attempts are counted per client IP (behind a trusted proxy, the address it forwards)."""
from fastapi import HTTPException, Request

from app.core.config import RATE_LIMIT_DISABLED, TRUSTED_PROXY
from app.core.ratelimit import RateLimiter

DISABLED = RATE_LIMIT_DISABLED
_limiter = RateLimiter()


def client_ip(request: Request) -> str:
    if TRUSTED_PROXY:  # only enable when a proxy you control overwrites X-Forwarded-For
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(name: str, limit: int, window: int):
    def dependency(request: Request) -> None:
        if DISABLED:
            return
        retry = _limiter.check(f"{name}:{client_ip(request)}", limit, window)
        if retry is not None:
            raise HTTPException(429, "too many requests, try again later", headers={"Retry-After": str(retry)})
    return dependency


REGISTER = rate_limit("register", 10, 3600)
LOGIN = rate_limit("login", 10, 300)
ANALYZE = rate_limit("analyze", 10, 600)
UPLOAD = rate_limit("upload", 30, 3600)
SHARE = rate_limit("share", 30, 3600)
FILTER = rate_limit("filter", 120, 60)
