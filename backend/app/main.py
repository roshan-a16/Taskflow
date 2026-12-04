import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import apply_validators, client, ensure_indexes
from app.exceptions import register_exception_handlers
from app.routers import auth, comments, dashboard, projects, tasks, users

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    apply_validators()
    ensure_indexes()
    if settings.SEED_DEMO:
        from app.seed import seed_demo

        seed_demo()
    yield


app = FastAPI(
    title="TaskFlow API",
    description="Project & team management platform (MongoDB): JWT auth, role-based access (admin / project manager / developer).",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)
register_exception_handlers(app)

api = APIRouter(prefix="/api")
for r in (auth, users, projects, tasks, comments, dashboard):
    api.include_router(r.router)


@api.get("/health", tags=["System"])
def health():
    client.admin.command("ping")
    return {"status": "ok"}


app.include_router(api)
