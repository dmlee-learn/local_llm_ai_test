"""프로젝트 CRUD."""
from __future__ import annotations

import shutil

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import STORAGE_ROOT
from ..database import get_db
from ..models.db_models import (
    ApprovalRecord,
    Asset,
    Character,
    Episode,
    Job,
    Project,
    Prompt,
    Scene,
    Shot,
    WorldSetting,
)
from ..schemas.api_schemas import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> Project:
    p = Project(title=payload.title, description=payload.description)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def _pending_reviews(db: Session, project_id: int) -> int:
    """검토 대기(REVIEW) 상태의 캐릭터·세계관 수 — 대시보드 승인 대기 뱃지용."""
    chars = db.query(Character.id).filter_by(project_id=project_id, status="REVIEW").count()
    worlds = db.query(WorldSetting.id).filter_by(project_id=project_id, status="REVIEW").count()
    return chars + worlds


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)) -> list[dict]:
    projects = db.query(Project).order_by(Project.id.desc()).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "description": p.description,
            "status": p.status,
            "created_at": p.created_at,
            "pending_reviews": _pending_reviews(db, p.id),
        }
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)) -> dict:
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    return {
        "id": p.id,
        "title": p.title,
        "description": p.description,
        "status": p.status,
        "created_at": p.created_at,
        "pending_reviews": _pending_reviews(db, project_id),
    }


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)) -> None:
    """프로젝트와 관련 데이터·저장소 디렉터리를 함께 삭제."""
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")

    # scenes/shots는 project_id 컬럼이 없으므로 부모 테이블을 통해 순차 삭제
    ep_ids = [e[0] for e in db.query(Episode.id).filter_by(project_id=project_id)]
    if ep_ids:
        scene_ids = [s[0] for s in db.query(Scene.id).filter(Scene.episode_id.in_(ep_ids))]
        if scene_ids:
            db.query(Shot).filter(Shot.scene_id.in_(scene_ids)).delete(synchronize_session=False)
        db.query(Scene).filter(Scene.episode_id.in_(ep_ids)).delete(synchronize_session=False)

    # cascade가 없는 테이블은 명시 삭제 (source_documents는 Project cascade로 함께 삭제됨)
    for model in (WorldSetting, Character, Episode, Asset, Prompt, Job, ApprovalRecord):
        db.query(model).filter_by(project_id=project_id).delete(synchronize_session=False)

    db.delete(p)
    db.commit()

    proj_dir = STORAGE_ROOT / "projects" / str(project_id)
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
