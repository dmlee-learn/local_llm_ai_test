"""승인 관리 (agents.md 5번: 승인 여부와 생성 작업 상태는 별도)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.db_models import ApprovalRecord, Character, Project, WorldSetting
from ..schemas.api_schemas import ApprovalCreate, ApprovalOut

router = APIRouter(prefix="/projects/{project_id}/approvals", tags=["approvals"])


@router.post("", response_model=ApprovalOut, status_code=201)
def create_approval(project_id: int, payload: ApprovalCreate,
                    db: Session = Depends(get_db)) -> ApprovalRecord:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    _verify_entity(db, project_id, payload.entity_type, payload.entity_id)
    a = ApprovalRecord(project_id=project_id, entity_type=payload.entity_type,
                 entity_id=payload.entity_id, version=payload.version,
                 decision=payload.decision, comment=payload.comment)
    db.add(a)
    _apply_decision(db, project_id, payload)
    db.commit()
    db.refresh(a)
    return a


def _verify_entity(db: Session, project_id: int, entity_type: str, entity_id: int) -> None:
    model = {"world_setting": WorldSetting, "character": Character}.get(entity_type)
    if not model:
        raise HTTPException(400, f"승인 대상이 아닙니다: {entity_type}")
    obj = db.get(model, entity_id)
    if not obj or obj.project_id != project_id:
        raise HTTPException(404, "승인 대상을 찾을 수 없습니다.")


def _apply_decision(db: Session, project_id: int, payload: ApprovalCreate) -> None:
    model = {"world_setting": WorldSetting, "character": Character}.get(payload.entity_type)
    if not model:
        return
    obj = db.get(model, payload.entity_id)
    status_map = {"APPROVED": "APPROVED", "REJECTED": "REJECTED", "REVISION": "REVISION"}
    obj.status = status_map.get(payload.decision, obj.status)


@router.get("", response_model=list[ApprovalOut])
def list_approvals(project_id: int, db: Session = Depends(get_db)) -> list:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    return (db.query(ApprovalRecord).filter_by(project_id=project_id)
            .order_by(ApprovalRecord.id.desc()).all())
