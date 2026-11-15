"""원작 분석 + 바이블 생성 (승인 파이프라인 1단계)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents.analysis_agent import analyze_source
from ..agents.bible_agent import build_bible
from ..database import get_db
from ..models.db_models import Character, Project, SourceDocument, WorldSetting
from ..schemas.api_schemas import AnalyzeRequest, BibleOut
from ..services.llm_service import LLMService

router = APIRouter(prefix="/projects/{project_id}/bible", tags=["bible"])


def _llm() -> LLMService:
    return LLMService()


@router.post("/analyze")
def analyze(project_id: int, payload: AnalyzeRequest,
            db: Session = Depends(get_db)) -> dict:
    """원작 분석만 수행 (결과를 DB에 저장하지 않고 반환 — 사용자가 확인 후 /build 호출)."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    docs = db.query(SourceDocument).filter_by(project_id=project_id).all()
    text = payload.text or "\n\n---\n\n".join(d.content_text or "" for d in docs)
    if not text.strip():
        raise HTTPException(400, "분석할 원작 텍스트가 없습니다. 먼저 문서를 등록하세요.")
    return analyze_source(_llm(), text)


@router.post("/build", response_model=list[BibleOut], status_code=201)
def build(project_id: int, payload: AnalyzeRequest,
          db: Session = Depends(get_db)) -> list:
    """분석 결과를 DB에 버전 관리된 캐릭터/세계관으로 저장."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    analysis = payload.analysis or analyze_source(_llm(), payload.text)
    chars, world = build_bible(_llm(), db, project_id, analysis)
    db.commit()
    for c in chars:
        db.refresh(c)
    db.refresh(world)
    return [BibleOut.from_character(c) for c in chars] + [BibleOut.from_world(world)]


@router.get("/characters", response_model=list[BibleOut])
def list_characters(project_id: int, db: Session = Depends(get_db)) -> list:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    chars = (db.query(Character).filter_by(project_id=project_id)
             .order_by(Character.character_code).all())
    return [BibleOut.from_character(c) for c in chars]


@router.get("/world", response_model=BibleOut)
def get_world(project_id: int, db: Session = Depends(get_db)) -> BibleOut:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    from ..models.db_models import latest_version
    w = latest_version(db, WorldSetting, project_id)
    if not w:
        raise HTTPException(404, "세계관 설정이 없습니다. 먼저 /build를 호출하세요.")
    return BibleOut.from_world(w)
