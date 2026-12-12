from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import update

from .config import settings
from .db import SessionLocal, engine
from .models import Color
from .seed import NEW_COLOR_CODES, seed_database
from .routers import admin, ai_tryon, assistant, membership, nearby, phone_auth, post_drafts, salon_business, social, user


def _media_dir() -> Path:
    path = Path(settings.media_root)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[1] / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def migrate():
    from alembic import command
    from alembic.config import Config
    config = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    with engine.begin() as conn:
        config.attributes['connection'] = conn
        command.upgrade(config, 'head')
        conn.execute(update(Color).where(Color.is_new.is_(None)).values(is_new=Color.code.in_(NEW_COLOR_CODES)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment.strip().lower() == "production" and (
        len(settings.secret_key) < 32 or settings.secret_key.startswith(("replace-", "change-"))
    ):
        raise RuntimeError("生产环境必须配置独立的 SECRET_KEY")
    from .redaction import install
    install()
    migrate()
    with SessionLocal() as db:
        seed_database(db)
    from .ai_tryon_service import tryon_recovery_worker

    from .community_index import index_worker
    with tryon_recovery_worker(), index_worker():
        yield


app = FastAPI(
    title="甲语 NAILTALE API",
    description="美甲试戴、十指创作、社区、RAG 助手与管理工作台的第一版后端。",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
from .observability import RequestTrace
app.add_middleware(RequestTrace)

app.include_router(user.router)
app.include_router(phone_auth.router)
app.include_router(social.router)
app.include_router(post_drafts.router)
app.include_router(assistant.router)
app.include_router(ai_tryon.router)
app.include_router(nearby.router)
app.include_router(membership.router)
app.include_router(admin.router)
app.include_router(salon_business.router)
for public_folder in ("avatars", "posts", "ai-tryon/results"):
    directory = _media_dir() / public_folder
    directory.mkdir(parents=True, exist_ok=True)
    app.mount(f"/media/{public_folder}", StaticFiles(directory=str(directory)),
              name="media-" + public_folder.replace("/", "-"))


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
        "environment": settings.environment,
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "nailtale-api", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
