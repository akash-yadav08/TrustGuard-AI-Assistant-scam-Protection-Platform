import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

import app.models  # noqa: F401  (registers tables)
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.middleware.rate_limit import RateLimitMiddleware
from app.routes import analyze, auth, dashboard, reports
from app.utils.cache import get_cache
from app.utils.logging import configure_logging

settings = get_settings()
configure_logging(settings.is_production)
log = logging.getLogger("trustguard")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # create_all is fine for a first deployment; move to Alembic migrations before schema changes.
    Base.metadata.create_all(engine)
    log.info("TrustGuard started (env=%s, cache=%s)", settings.environment, get_cache().backend)
    yield


app = FastAPI(
    title="TrustGuard API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


for r in (auth.router, analyze.router, dashboard.router, reports.router):
    app.include_router(r)


@app.get("/health", tags=["ops"])
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"status": "unhealthy"}, status_code=503)
    return {"status": "ok", "cache": get_cache().backend}


# Prometheus metrics at /metrics. Do not expose this path publicly (see nginx.conf).
Instrumentator().instrument(app).expose(app, include_in_schema=False)
