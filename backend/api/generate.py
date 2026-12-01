"""프롬프트 생성 + ComfyUI 이미지/영상 생성 (승인 파이프라인 3~4단계)."""
from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..agents.prompt_agent import make_prompts
from ..config import STORAGE_ROOT, get_comfyui_config
from ..database import SessionLocal, get_db
from ..models.db_models import (
    Asset,
    Character,
    Episode,
    Job,
    Project,
    Prompt,
    Scene,
    Shot,
    WorldSetting,
    latest_version,
    next_version,
)
from ..schemas.api_schemas import (
    BatchGenerateOut,
    BatchGenerateRequest,
    BatchShotResult,
    CharacterImageOut,
    CharacterImageRequest,
    GenerateOut,
    GenerateRequest,
)
from ..services.asset_service import save_asset
from ..services.comfyui_service import ComfyUIService
from ..services.llm_service import LLMService

router = APIRouter(prefix="/projects/{project_id}/generate", tags=["generate"])


def _llm() -> LLMService:
    return LLMService()


@router.post("/prompts/{shot_id}")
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
    for kind, text in (("image", img), ("video", vid)):
        p = Prompt(project_id=project_id, shot_id=shot.id, kind=kind,
                   version=next_version(db, Prompt, project_id), text=text)
        db.add(p)
    db.commit()
    return {"image_prompt": img, "video_prompt": vid}


def _episode_project(db: Session, episode_id: int) -> int:
    ep = db.get(Episode, episode_id)
    return ep.project_id if ep else -1


def _ensure_prompts(db: Session, project_id: int, shot_id: int,
                    llm: LLMService) -> bool:
    """컷의 image/video 프롬프트가 없으면 LLM으로 생성. 이미 있으면 False."""
    have_img = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id,
                                            kind="image").first() is not None)
    have_vid = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id,
                                            kind="video").first() is not None)
    if have_img and have_vid:
        return False
    shot = db.get(Shot, shot_id)
    if not shot:
        return False
    scene = db.get(Scene, shot.scene_id)
    bibles: list[dict] = []
    for code in shot.character_codes or []:
        c = latest_version(db, Character, project_id, Character.character_code == code)
        if c:
            bibles.append({"name": c.name,
                          "visual_identity": (c.content.get("visual_identity") or {}).get("value", "")})
    world = latest_version(db, WorldSetting, project_id)
    world_summary = ((world.content.get("visual_summary") or {}).get("value", "")) if world else ""
    img, vid = make_prompts(llm, {"camera": shot.camera, "action": shot.action,
                                  "location": scene.location if scene else None},
                            bibles, world_summary)
    if not have_img:
        db.add(Prompt(project_id=project_id, shot_id=shot_id, kind="image",
                      version=next_version(db, Prompt, project_id), text=img))
    if not have_vid:
        db.add(Prompt(project_id=project_id, shot_id=shot_id, kind="video",
                      version=next_version(db, Prompt, project_id), text=vid))
    return True


@router.post("/batch", response_model=BatchGenerateOut, status_code=201)
def batch_generate(project_id: int, payload: BatchGenerateRequest,
                   background_tasks: BackgroundTasks,
                   db: Session = Depends(get_db)) -> BatchGenerateOut:
    """여러 컷의 프롬프트 자동 생성 + 이미지 Job 일괄 등록."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    llm = _llm()
    results: list[BatchShotResult] = []
    for shot_id in payload.shot_ids:
        try:
            if not db.get(Shot, shot_id):
                results.append(BatchShotResult(shot_id=shot_id, prompt_generated=False,
                                               error="컷을 찾을 수 없습니다."))
                continue
            scene = db.get(Scene, db.get(Shot, shot_id).scene_id)
            ep_pid = _episode_project(db, scene.episode_id) if scene else -1
            if ep_pid != project_id:
                results.append(BatchShotResult(shot_id=shot_id, prompt_generated=False,
                                               error="해당 컷은 이 프로젝트에 속하지 않습니다."))
                continue
            prompt_generated = _ensure_prompts(db, project_id, shot_id, llm)
            db.commit()
            job = Job(project_id=project_id, kind="image", status="PENDING",
                      input_payload={"shot_id": shot_id, "width": 1024,
                                     "height": 576, "seed": None,
                                     "reference_image_id": None})
            db.add(job)
            db.commit()
            db.refresh(job)
            background_tasks.add_task(_run_comfyui_job, job.id)
            results.append(BatchShotResult(shot_id=shot_id, prompt_generated=prompt_generated,
                                           job_id=job.id))
        except Exception as e:  # noqa: BLE001
            db.rollback()
            results.append(BatchShotResult(shot_id=shot_id, prompt_generated=False,
                                           error=str(e)))
    return BatchGenerateOut(results=results, total=len(results))


I2V_TMP_DIR: str | None = None


def _i2v_dir() -> str:
    global I2V_TMP_DIR
    if I2V_TMP_DIR is None:
        I2V_TMP_DIR = tempfile.mkdtemp(prefix="aidrama_i2v_")
    return I2V_TMP_DIR


def _read_asset_bytes(a: Asset) -> bytes:
    from ..config import STORAGE_ROOT
    p = Path(STORAGE_ROOT) / a.file_path
    if p.suffix == ".url":
        url = p.read_text(encoding="utf-8").strip()
        return httpx.get(url, timeout=120).content
    return p.read_bytes()


def _stage_reference_image(db: Session, project_id: int, shot_id: int,
                           reference_image_id: int | None) -> str | None:
    """I2V 입력 이미지: 참조 asset 바이트를 임시 디렉터리에 놓고 ComfyUI 접근용 key 반환.

    ComfyUI가 백엔드의 /i2v_input/{key} 로컬 URL을 LoadImage로 불러오도록 한다."""
    target_id = reference_image_id
    if target_id is None:
        latest = (db.query(Asset).filter_by(project_id=project_id, shot_id=shot_id, kind="image")
                  .order_by(Asset.id.desc()).first())
        target_id = latest.id if latest else None
    if target_id is None:
        return None
    a = db.get(Asset, target_id)
    if not a or a.project_id != project_id or a.kind != "image":
        raise HTTPException(400, "참조 이미지가 없습니다. 먼저 이미지를 생성하세요.")
    key = f"{a.id}_{uuid.uuid4().hex[:8]}"
    ext = "png"
    with open(Path(_i2v_dir()) / f"{key}.{ext}", "wb") as f:
        f.write(_read_asset_bytes(a))
    return key


def _run_comfyui_job(job_id: int) -> None:
    """백그라운드에서 ComfyUI 생성을 실행하고 Job 상태를 갱신한다.

    Job 경계: 어떤 실패든 FAILED 상태로 기록해 입력값/오류 로그를 보존한다 (agents.md 12번).
    """
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        input_payload = job.input_payload or {}
        project_id = job.project_id
        shot_id = input_payload.get("shot_id")
        kind = job.kind
        image_url: str | None = None
        if kind == "video" and input_payload.get("reference_image_id") is not None:
            key = _stage_reference_image(
                db, project_id, shot_id, input_payload.get("reference_image_id"))
            if key:
                base = os.environ.get(
                    "COMFYUI_INPUT_CALLBACK_BASE", "http://127.0.0.1:8000").rstrip("/")
                image_url = f"{base}/i2v_input/{key}.png"
        try:
            comfy = ComfyUIService(base_url=get_comfyui_config()["base_url"])
            prompt = _prompt_text(db, project_id, shot_id, kind) + _style_suffix(db, project_id, kind)
            result = comfy.generate(
                kind, prompt,
                width=input_payload.get("width", 1024),
                height=input_payload.get("height", 576),
                seed=input_payload.get("seed"),
                image_url=image_url)
            files = result.get("files", [])
            if files:
                asset_path: str | None = None
                try:
                    data = httpx.get(files[0], timeout=120).content
                    asset_path = save_asset(STORAGE_ROOT, project_id, kind, data=data)
                except (httpx.HTTPError, OSError):
                    asset_path = save_asset(STORAGE_ROOT, project_id, kind, url=files[0])
                db.add(Asset(project_id=project_id, shot_id=shot_id, kind=kind,
                             file_path=asset_path, job_id=job.id))
            job.status = "SUCCEEDED"
            job.result = {"prompt_id": result.get("prompt_id"), "files": files}
        except Exception as e:  # noqa: BLE001
            job.status = "FAILED"
            job.error_log = str(e)
        db.commit()
    finally:
        db.close()


@router.post("", response_model=GenerateOut, status_code=201)
def generate(project_id: int, payload: GenerateRequest, background_tasks: BackgroundTasks,
             db: Session = Depends(get_db)) -> dict:
    """ComfyUI 이미지/영상 생성 — Job을 만들어 즉시 반환하고 백그라운드에서 실행한다.

    video + reference_image_id: I2V (승인된 이미지 기반 영상 생성).
    seed: 재생성 시 동일 시드 재사용으로 일관성 유지.
    """
    if not db.get(Shot, payload.shot_id):
        raise HTTPException(404, "컷을 찾을 수 없습니다.")
    _prompt_text(db, project_id, payload.shot_id, payload.kind)  # 없으면 400
    if payload.kind == "video" and payload.reference_image_id is not None:
        a = db.get(Asset, payload.reference_image_id)
        if not a or a.project_id != project_id or a.kind != "image":
            raise HTTPException(400, "참조 이미지가 없습니다.")
    job = Job(project_id=project_id, kind=payload.kind, status="PENDING",
              input_payload={"shot_id": payload.shot_id, "width": payload.width,
                             "height": payload.height, "seed": payload.seed,
                             "reference_image_id": payload.reference_image_id})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_comfyui_job, job.id)
    return {"job_id": job.id, "status": job.status, "result": None, "error": None}


@router.get("/prompts/{shot_id}")
def get_shot_prompts(project_id: int, shot_id: int, db: Session = Depends(get_db)) -> dict:
    """1개 컷의 최신 image/video 프롬프트 조회 (편집 화면 초기화용)."""
    if not db.get(Shot, shot_id):
        raise HTTPException(404, "컷을 찾을 수 없습니다.")
    out: dict[str, str | None] = {}
    for kind in ("image", "video"):
        p = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id, kind=kind)
             .order_by(Prompt.version.desc()).first())
        out[f"{kind}_prompt"] = p.text if p else None
    return out


@router.get("/i2v_input/{key}.png", include_in_schema=False)
def serve_i2v_input(key: str) -> FileResponse:
    """I2V용 임시 입력 이미지 서빙 — ComfyUI LoadImage가 이 URL을 fetch."""
    p = Path(_i2v_dir()) / f"{key}.png"
    if not p.is_file():
        raise HTTPException(404, "입력 이미지가 없습니다.")
    return FileResponse(p, media_type="image/png")


# ---------------------------------------------------------------- jobs / assets
@router.get("/jobs/{job_id}")
def get_job(project_id: int, job_id: int, db: Session = Depends(get_db)) -> dict:
    """생성 작업 상태 조회 — 프론트엔드 폴링용."""
    job = db.get(Job, job_id)
    if not job or job.project_id != project_id:
        raise HTTPException(404, "작업을 찾을 수 없습니다.")
    assets = (db.query(Asset).filter_by(job_id=job.id).all())
    return {"job_id": job.id, "kind": job.kind, "status": job.status,
            "result": job.result, "error": job.error_log,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "assets": [{"id": a.id, "kind": a.kind, "file_path": a.file_path} for a in assets]}


@router.get("/assets")
def list_assets(project_id: int, shot_id: int | None = None, db: Session = Depends(get_db)) -> list:
    """프로젝트의 생성 결과물 목록 (최신순)."""
    q = db.query(Asset).filter_by(project_id=project_id)
    if shot_id is not None:
        q = q.filter_by(shot_id=shot_id)
    assets = q.order_by(Asset.id.desc()).all()
    return [{"id": a.id, "shot_id": a.shot_id, "kind": a.kind,
             "file_path": a.file_path, "job_id": a.job_id,
             "created_at": a.created_at.isoformat() if a.created_at else None}
            for a in assets]


def _prompt_text(db: Session, project_id: int, shot_id: int, kind: str) -> str:
    p = (db.query(Prompt).filter_by(project_id=project_id, shot_id=shot_id, kind=kind)
         .order_by(Prompt.version.desc()).first())
    if not p:
        raise HTTPException(400, f"{kind} 프롬프트가 없습니다. 먼저 /prompts를 호출하세요.")
    return p.text


def _style_suffix(db: Session, project_id: int, kind: str) -> str:
    """프로젝트 선택 스타일 프롬프트 — image/video 생성 프롬프트 끝에 추가해 분위기 일관성 유지."""
    if kind != "image":
        return ""
    p = db.get(Project, project_id)
    if not p or not p.style:
        return ""
    presets = p.style_presets if isinstance(p.style_presets, list) else []
    for x in presets:
        if x.get("id") == p.style:
            return ", " + (x.get("prompt") or "").strip()
    return ""


# ---------------------------------------------------------------- character image
@router.post("/characters/{character_id}/image", response_model=CharacterImageOut, status_code=201)
def generate_character_image(
    project_id: int, character_id: int,
    payload: CharacterImageRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> CharacterImageOut:
    """캐릭터 기준 이미지(마스터 샷) ComfyUI 생성 — Job을 만들어 즉시 반환."""
    char = db.get(Character, character_id)
    if not char or char.project_id != project_id:
        raise HTTPException(404, "캐릭터를 찾을 수 없습니다.")
    visual_identity = (char.content.get("visual_identity") or {}).get("value", "")
    if not visual_identity.strip():
        raise HTTPException(400, "visual_identity가 없습니다. 먼저 바이블을 생성하세요.")
    world = latest_version(db, WorldSetting, project_id)
    world_summary = ((world.content.get("visual_summary") or {}).get("value", "")) if world else ""
    prompt_text = f"character reference sheet, {visual_identity}"
    if world_summary:
        prompt_text += f", {world_summary}"
    prompt_text += ", studio lighting, neutral background, full body, cinematic, high detail"
    prompt_text += _style_suffix(db, project_id, "image")

    job = Job(project_id=project_id, kind="image", status="PENDING",
              input_payload={"character_id": char.id, "character_code": char.character_code,
                             "width": payload.width, "height": payload.height,
                             "seed": payload.seed})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_character_image_job, job.id, char.character_code,
                              prompt_text, payload.width, payload.height, payload.seed)
    return CharacterImageOut(job_id=job.id, character_code=char.character_code)


def _run_character_image_job(
    job_id: int, character_code: str, prompt_text: str,
    width: int, height: int, seed: int | None,
) -> None:
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        project_id = job.project_id
        try:
            comfy = ComfyUIService(base_url=get_comfyui_config()["base_url"])
            result = comfy.generate("image", prompt_text, width=width, height=height, seed=seed)
            files = result.get("files", [])
            if files:
                asset_path: str | None = None
                try:
                    data = httpx.get(files[0], timeout=120).content
                    asset_path = save_asset(STORAGE_ROOT, project_id, "image", data=data)
                except (httpx.HTTPError, OSError):
                    asset_path = save_asset(STORAGE_ROOT, project_id, "image", url=files[0])
                db.add(Asset(project_id=project_id, character_code=character_code,
                             kind="image", file_path=asset_path, job_id=job.id,
                             source_version={"character_code": character_code}))
            job.status = "SUCCEEDED"
            job.result = {"prompt_id": result.get("prompt_id"), "files": files}
        except Exception as e:  # noqa: BLE001
            job.status = "FAILED"
            job.error_log = str(e)
        db.commit()
    finally:
        db.close()


@router.get("/characters/{character_code}/assets")
def character_assets(project_id: int, character_code: str,
                     db: Session = Depends(get_db)) -> list:
    """캐릭터의 기준 이미지 asset 목록 (최신순)."""
    assets = (db.query(Asset)
              .filter(Asset.project_id == project_id,
                      Asset.character_code == character_code,
                      Asset.kind == "image")
              .order_by(Asset.id.desc()).all())
    return [{"id": a.id, "kind": a.kind, "file_path": a.file_path,
             "job_id": a.job_id,
             "created_at": a.created_at.isoformat() if a.created_at else None}
            for a in assets]
