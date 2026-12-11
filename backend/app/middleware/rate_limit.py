"""Per-IP fixed-window rate limiting (Redis-backed when available)."""
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import get_settings
from app.utils.cache import get_cache

_EXEMPT = ("/health", "/metrics", "/docs", "/openapi.json")
WINDOW = 60


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy:
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path.startswith(_EXEMPT) or request.method == "OPTIONS":
            return await call_next(request)

        s = get_settings()
        is_auth = path.startswith("/api/auth/")
        limit = s.auth_rate_limit_per_minute if is_auth else s.rate_limit_per_minute
        bucket = int(time.time() // WINDOW)
        key = f"rl:{'auth' if is_auth else 'api'}:{client_ip(request)}:{bucket}"
        count = get_cache().incr_window(key, WINDOW)
        if count > limit:
            retry = WINDOW - int(time.time() % WINDOW)
            return JSONResponse(
                {"detail": "Too many requests. Please slow down."},
                status_code=429,
                headers={"Retry-After": str(retry)},
            )
        return await call_next(request)
