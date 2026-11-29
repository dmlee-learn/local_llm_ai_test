"""AIDramaAgent — FastAPI 애플리케이션 진입점."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from .api.approvals import router as approvals_router
from .api.assets import router as assets_router
from .api.bible import router as bible_router
from .api.continuity import router as continuity_router
from .api.documents import router as documents_router
from .api.generate import router as generate_router
from .api.projects import router as projects_router
from .api.script import router as script_router
from .api.settings import router as settings_router
from .config import CORS_ORIGINS
from .database import init_db
from .services.llm_service import LLMNotConfiguredError

WEB_DIR = Path(__file__).resolve().parent / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 시작/종료 훅 (on_event 대체 — on_event는 deprecated)."""
    init_db()
    yield


app = FastAPI(title="AIDramaAgent API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(LLMNotConfiguredError)
async def _llm_not_configured(request: Request, exc: LLMNotConfiguredError):
    """LLM 미설정 → 503 (Web UI에서 설정하도록 안내)."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def index() -> HTMLResponse:
    """Web UI — LLM 설정 페이지."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


# 모든 비즈니스 API는 /api prefix로 통일 등록한다.
# frontend/lib/api.ts 와 AGENTS.md §7(백엔드 API)과 반드시 일치시켜야 한다.
# (doc/memory.md G-001 — prefix 없이 등록하면 프론트엔드 404 발생)
API_PREFIX = "/api"

app.include_router(projects_router, prefix=API_PREFIX)
app.include_router(documents_router, prefix=API_PREFIX)
app.include_router(bible_router, prefix=API_PREFIX)
app.include_router(script_router, prefix=API_PREFIX)
app.include_router(approvals_router, prefix=API_PREFIX)
app.include_router(generate_router, prefix=API_PREFIX)
app.include_router(assets_router, prefix=API_PREFIX)
app.include_router(continuity_router, prefix=API_PREFIX)

# LLM 설정 — 프론트엔드(Next.js /settings 페이지)는 /api/settings/llm 호출.
app.include_router(settings_router, prefix=API_PREFIX)
# Web UI(backend/web/index.html) 호환 — /api prefix 없음 (index.html의 fetch("/settings/llm")과 일치).
app.include_router(settings_router)