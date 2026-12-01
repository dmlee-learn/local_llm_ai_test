"""시나리오 분해 (승인 파이프라인 2단계): 에피소드 -> 장면 -> 컷."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents.script_agent import break_down_script, map_character_codes
from ..database import get_db
from ..models.db_models import Asset, Character, Episode, Project, Scene, Shot
from ..schemas.api_schemas import ScriptOut, ScriptRequest
from ..services.llm_service import LLMService

router = APIRouter(prefix="/projects/{project_id}/script", tags=["script"])


def _llm() -> LLMService:
    return LLMService()


@router.post("/breakdown")
def breakdown(project_id: int, payload: ScriptRequest,
              db: Session = Depends(get_db)) -> list:
    """줄거리를 에피소드/장면/컷 구조로 분해 (DB 저장 전 확인용)."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    chars = db.query(Character).filter_by(project_id=project_id).all()
    names = [c.name for c in chars]
    if not names:
        raise HTTPException(400, "캐릭터가 없습니다. 먼저 바이블을 생성하세요.")
    return break_down_script(_llm(), payload.synopsis, names)


@router.post("/save", response_model=list[ScriptOut], status_code=201)
def save(project_id: int, payload: ScriptRequest,
         db: Session = Depends(get_db)) -> list:
    """분해 결과를 DB에 저장 (에피소드/장면/컷)."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    chars = {c.name: c.character_code for c in
             db.query(Character).filter_by(project_id=project_id).all()}
    episodes_data = payload.episodes or break_down_script(
        _llm(), payload.synopsis, list(chars.keys()))
    map_character_codes(episodes_data, chars)

    saved: list[Episode] = []
    for i, ep in enumerate(episodes_data, start=1):
        e = Episode(project_id=project_id, number=i,
                    title=ep.get("title", f"EP{i}"), summary=ep.get("summary"))
        db.add(e)
        db.flush()
        for j, sc in enumerate(ep.get("scenes", []), start=1):
            s = Scene(episode_id=e.id, number=j, title=sc.get("title"),
                      location=sc.get("location"), time_of_day=sc.get("time_of_day"),
                      summary=sc.get("summary"))
            db.add(s)
            db.flush()
            for k, sh in enumerate(sc.get("shots", []), start=1):
                cam = sh.get("camera")
                if isinstance(cam, str):
                    cam = cam.strip()
                    cam = {"shot_size": cam} if cam else None
                db.add(Shot(scene_id=s.id, number=k,
                            camera=cam, action=sh.get("action"),
                            character_codes=sh.get("character_codes", [])))
        saved.append(e)
    db.commit()
    for e in saved:
        db.refresh(e)
    return [ScriptOut.from_episode(e) for e in saved]


@router.get("", response_model=list[ScriptOut])
def list_scripts(project_id: int, db: Session = Depends(get_db)) -> list:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    eps = (db.query(Episode).filter_by(project_id=project_id)
           .order_by(Episode.number).all())
    if not eps:
        return []
    shot_ids: list[int] = []
    for e in eps:
        for s in e.scenes:
            for sh in s.shots:
                shot_ids.append(sh.id)
    assets = (db.query(Asset).filter(Asset.shot_id.in_(shot_ids),
                                    Asset.project_id == project_id,
                                    Asset.kind == "image")
              .order_by(Asset.id.desc())
              .all())
    shot_asset: dict[int, int] = {}
    for a in assets:
        if a.shot_id is not None:
            shot_asset[a.shot_id] = a.id
    out: list[ScriptOut] = []
    for e in eps:
        script_out = ScriptOut.from_episode(e)
        for sc in script_out.scenes:
            for sh in sc.shots:
                sh.asset_id = shot_asset.get(sh.id)
        out.append(script_out)
    return out
