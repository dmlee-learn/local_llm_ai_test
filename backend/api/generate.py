"""프롬프트 생성 + ComfyUI 이미지/영상 생성 (승인 파이프라인 3~4단계)."""
from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents.prompt_agent import make_prompts
from ..config import COMFYUI_BASE_URL, STORAGE_ROOT
from ..database import get_db
from ..models.db_models import (
    Character,
    Job,
    Prompt,
    Scene,
    Shot,
    WorldSetting,
    latest_version,
)
from ..schemas.api_schemas import GenerateOut, GenerateRequest
from ..services.asset_service import save_asset
from ..services.comfyui_service import ComfyUIService
from ..services.llm_service import LLMService

router = APIRouter(prefix="/projects/{project_id}/generate", tags=["generate"])


def _llm() -> LLMService:
    return LLMService()


@router.post("/prompts")
def make_shot_prompts(project_id: int, shot_id: int,
                      db: Session = Depends(get_db)) -> dict:
    """1개 컷의 image/video 프롬프트 생성 (DB에 Prompt 버전으로 저장)."""
    if not db.get(Shot, shot_id):
        raise HTTPException(404, "컷을 찾을 수 없습니다.")
    shot = db.get(Shot, shot_id)
    scene = db.get(Scene, shot.scene_id)
    ep_project_id = _episode_project(db, scene.episode_id)
    if ep_project_id != project_id:
        raise HTTPException(403, "해당 컷은 이 프로젝트에 속하지 않습니다.")

    bibles = []
    for code in shot.character_codes or []:
        c = latest_version(db, Character, project_id, Character.character_code == code)
        if c:
            bibles.append({"name": c.name,
                           "visual_identity": (c.content.get("visual_identity") or {}).get("value", "")})
    world = latest_version(db, WorldSetting, project_id)
    world_summary = ((world.content.get("visual_summary") or {}).get("value", "")) if world else ""

    img, vid = make_prompts(_llm(), {"camera": shot.camera, "action": shot.action,
                                     "location": scene.location}, bibles, world_summary)
    from ..models.db_models import next_version
    for kind, text in (("image", img), ("video", vid)):
        p = Prompt(project_id=project_id, shot_id=shot.id, kind=kind,
                   version=next_version(db, Prompt, project_id), text=text)
        db.add(p)
    db.commit()
    return {"image_prompt": img, "video_prompt": vid}


def _episode_project(db: Session, episode_id: int) -> int:
    from ..models.db_models import Episode
    ep = db.get(Episode, episode_id)
    return ep.project_id if ep else -1


@router.post("", response_model=GenerateOut, status_code=201)
def generate(project_id: int, payload: GenerateRequest,
             db: Session = Depends(get_db)) -> dict:
    """ComfyUI로 이미지/영상 생성. Job으로 상태 추적."""
    if not db.get(Shot, payload.shot_id):
        raise HTTPException(404, "컷을 찾을 수 없습니다.")
    job = Job(project_id=project_id, kind=payload.kind, status="RUNNING",
              input_payload={"shot_id": payload.shot_id, "width": payload.width,
                             "height": payload.height})
    db.add(job)
    db.commit()
    try:
        comfy = ComfyUIService(base_url=COMFYUI_BASE_URL)
        result = comfy.generate(payload.kind, _prompt_text(db, project_id, payload.shot_id, payload.kind),
                                width=payload.width, height=payload.height)
        files = result.get("files", [])
        asset_path = None
        if files:
            try:
                data = httpx.get(files[0], timeout=120).content
                asset_path = save_asset(STORAGE_ROOT, project_id,
                                        payload.kind, data=data)
            except (httpx.HTTPError, OSError):
                asset_path = save_asset(STORAGE_ROOT, project_id,
                                        payload.kind, url=files[0])
        job.status = "SUCCEEDED"
        job.result = {"prompt_id": result.get("prompt_id"), "files": files}
        if asset_path:
            from ..models.db_models import Asset as A
            db.add(A(project_id=project_id, shot_id=payload.shot_id,
                     kind=payload.kind, file_path=asset_path, job_id=job.id))
    # Job 경계: 어떤 실패든 FAILED 상태로 기록해 입력값/오류 로그를 보존한다 (agents.md 12번)
    except Exception as e:  # noqa: BLE001
        job.status = "FAILED"
        job.error_log = str(e)
    db.commit()
    db.refresh(job)
    return {"job_id": job.id, "status": job.status,
            "result": job.result, "error": job.error_log}


def _prompt_text(db: Session, project_id: int, shot_id: int, kind: str) -> str:
    p = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id, kind=kind)
         .order_by(Prompt.version.desc()).first())
    if not p:
        raise HTTPException(400, f"{kind} 프롬프트가 없습니다. 먼저 /prompts를 호출하세요.")
    return p.text
