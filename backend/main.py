"""AIDramaAgent — FastAPI 애플리케이션 진입점."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from .config import CORS_ORIGINS
from .database import init_db
from .services.llm_service import LLMNotConfiguredError
from .api.projects import router as projects_router
from .api.documents import router as documents_router
from .api.bible import router as bible_router
from .api.script import router as script_router
from .api.approvals import router as approvals_router
from .api.generate import router as generate_router

WEB_DIR = Path(__file__).resolve().parent / "web"

app = FastAPI(title="AIDramaAgent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.exception_handler(LLMNotConfiguredError)
async def _llm_not_configured(request: Request, exc: LLMNotConfiguredError):
    """LLM 미설정 → 503 (Web UI에서 설정하도록 안내)."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def index() -> HTMLResponse:
    """Web UI — LLM 설정 페이지."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


app.include_router(projects_router)
app.include_router(documents_router)
app.include_router(bible_router)
app.include_router(script_router)
app.include_router(approvals_router)
app.include_router(generate_router)