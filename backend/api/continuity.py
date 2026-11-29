"""연속성 검수 API (agents.md Phase 2) — 비동기 Job으로 실행."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents.continuity_agent import check_continuity
from ..database import SessionLocal, get_db
from ..models.db_models import (
    Character,
    Job,
    Prompt,
    Scene,
    Shot,
    WorldSetting,
    latest_version,
)
from ..services.llm_service import LLMService

router = APIRouter(prefix="/projects/{project_id}/continuity", tags=["continuity"])


def _llm() -> LLMService:
    return LLMService()


def _episode_project(db: Session, episode_id: int) -> int:
    from ..models.db_models import Episode
    ep = db.get(Episode, episode_id)
    return ep.project_id if ep else -1


def _character_bibles(db: Session, project_id: int, shot: Shot) -> list[dict]:
    out = []
    for code in shot.character_codes or []:
        c = latest_version(db, Character, project_id, Character.character_code == code)
        if not c:
            continue
        content = c.content or {}
        out.append({
            "name": c.name,
            "visual_identity": (content.get("visual_identity") or {}).get("value", ""),
            "appearance": (content.get("appearance") or {}).get("value", {}),
            "key_scenes": (content.get("key_scenes") or {}).get("value", []),
        })
    return out


def _world_settings(db: Session, project_id: int) -> dict:
    w = latest_version(db, WorldSetting, project_id)
    if not w:
        return {}
    content = w.content or {}
    return {
        "visual_summary": (content.get("visual_summary") or {}).get("value", ""),
        "era": (content.get("era") or {}).get("value"),
        "location": (content.get("location") or {}).get("value"),
        "atmosphere": (content.get("atmosphere") or {}).get("value"),
        "rules": (content.get("rules") or {}).get("value"),
    }


def _latest_prompt(db: Session, project_id: int, shot_id: int, kind: str) -> str | None:
    p = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id, kind=kind)
         .order_by(Prompt.version.desc()).first())
    return p.text if p else None


def _run_continuity_job(job_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        input_payload = job.input_payload or {}
        project_id = job.project_id
        shot_id = input_payload.get("shot_id")
        try:
            shot = db.get(Shot, shot_id)
            scene = db.get(Scene, shot.scene_id)
            image_prompt = _latest_prompt(db, project_id, shot_id, "image") or ""
            video_prompt = _latest_prompt(db, project_id, shot_id, "video") or ""
            result = check_continuity(
                _llm(),
                {"camera": shot.camera, "action": shot.action, "location": scene.location},
                image_prompt, video_prompt,
                _character_bibles(db, project_id, shot),
                _world_settings(db, project_id),
            )
            job.status = "SUCCEEDED"
            job.result = {"consistent": result.consistent, "summary": result.summary,
                         "issues": [i.model_dump() for i in result.issues]}
        except Exception as e:  # noqa: BLE001 — Job 경계: 실패를 FAILED에 보존
            job.status = "FAILED"
            job.error_log = str(e)
        db.commit()
    finally:
        db.close()


@router.post("/check", status_code=201)
def check(project_id: int, shot_id: int, background_tasks: BackgroundTasks,
          db: Session = Depends(get_db)) -> dict:
    """1개 컷의 프롬프트를 바이블/세계관과 대조해 연속성 문제를 검수한다 (비동기)."""
    shot = db.get(Shot, shot_id)
    if not shot:
        raise HTTPException(404, "컷을 찾을 수 없습니다.")
    scene = db.get(Scene, shot.scene_id)
    if _episode_project(db, scene.episode_id) != project_id:
        raise HTTPException(403, "해당 컷은 이 프로젝트에 속하지 않습니다.")
    if not _latest_prompt(db, project_id, shot_id, "image"):
        raise HTTPException(400, "이미지 프롬프트가 없습니다. 먼저 프롬프트를 생성하세요.")
    job = Job(project_id=project_id, kind="continuity", status="PENDING",
              input_payload={"shot_id": shot_id})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_continuity_job, job.id)
    return {"job_id": job.id, "status": job.status}


@router.get("/jobs/{job_id}")
def get_job(project_id: int, job_id: int, db: Session = Depends(get_db)) -> dict:
    job = db.get(Job, job_id)
    if not job or job.project_id != project_id:
        raise HTTPException(404, "작업을 찾을 수 없습니다.")
    return {"job_id": job.id, "kind": job.kind, "status": job.status,
            "result": job.result, "error": job.error_log}