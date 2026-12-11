import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import require_api_key
from app.db import init_db
from app.logging_mw import log_requests
from app.routers import categories, expenses, logs, rates, stats
from app.version import APP_VERSION, GIT_COMMIT

STARTED_AT = datetime.now(timezone.utc)
CORS_ORIGINS = os.environ.get(
    "CORS_ORIGINS",
    "https://anastasiia-hodiak.politechlinux.webuniverseua.com,http://localhost:8080,http://127.0.0.1:8080",
).split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Expenses API",
    description="Трекер витрат з курсами валют НБУ. Курсова робота, Годяк Анастасія, КІСК-12.",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.middleware("http")(log_requests)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["X-API-Key", "Content-Type"],
)

for router in (categories.router, expenses.router, rates.router, stats.router, logs.router):
    app.include_router(router, dependencies=[Depends(require_api_key)])


@app.get("/health", tags=["service"])
def health():
    """Чи працює сервіс."""
    return {"status": "ok", "started_at": STARTED_AT.isoformat(timespec="seconds")}


@app.get("/version", tags=["service"])
def version():
    """Версія застосунку і git-хеш коміту."""
    return {"version": APP_VERSION, "git_commit": GIT_COMMIT}
