"""FastAPI application entrypoint for TechDebt Intelligence."""

import time
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Dict, List

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import (
    analysis,
    analytics,
    audit,
    auth,
    notifications,
    projects,
    recommendations,
    repositories,
    submissions,
    tasks,
    users,
)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging import get_logger
from app.core.seed import seed_rbac_and_dev_users
import app.models  # noqa: F401

settings = get_settings()
logger = get_logger("api")

# Simple in-memory sliding-window rate limiter (use Redis in multi-worker production)
_rate_buckets: Dict[str, List[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_rbac_and_dev_users(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TechDebt Intelligence API",
    description="Enterprise Technical Debt & AI Refactoring Management Platform API",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_and_security_headers(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = [t for t in _rate_buckets[client_ip] if now - t < 60.0]
    if len(window) >= settings.RATE_LIMIT_PER_MINUTE and settings.APP_ENV != "test":
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please retry later."},
        )
    window.append(now)
    _rate_buckets[client_ip] = window

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "env": settings.APP_ENV}


for router_module in (
    auth,
    users,
    projects,
    repositories,
    analysis,
    recommendations,
    tasks,
    submissions,
    analytics,
    notifications,
    audit,
):
    app.include_router(router_module.router, prefix=settings.API_V1_PREFIX)
