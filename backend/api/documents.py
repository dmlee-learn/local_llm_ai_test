"""원작 문서 업로드/등록 (텍스트 또는 DOCX/PDF 파일)."""
from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import STORAGE_ROOT
from ..database import get_db
from ..models.db_models import Project, SourceDocument
from ..schemas.api_schemas import DocumentContentOut, DocumentCreate, DocumentOut
from ..services.document_service import extract_text

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])


def _check_project(db: Session, project_id: int) -> None:
    if not db.get(Project, project_id):
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")


@router.post("", response_model=DocumentOut, status_code=201)
def create_document(project_id: int, payload: DocumentCreate,
                     db: Session = Depends(get_db)) -> SourceDocument:
    _check_project(db, project_id)
    doc = SourceDocument(project_id=project_id, content_text=payload.text,
                         char_count=len(payload.text))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/upload", response_model=DocumentOut, status_code=201)
def upload_document(project_id: int, file: UploadFile = File(...),
                    db: Session = Depends(get_db)) -> SourceDocument:
    _check_project(db, project_id)
    content = file.file.read()
    try:
        text = extract_text(file.filename or "upload.txt", content)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not text.strip():
        raise HTTPException(400, "본문을 추출할 수 없는 파일입니다.")
    src_dir = STORAGE_ROOT / "projects" / str(project_id) / "sources"
    src_dir.mkdir(parents=True, exist_ok=True)
    rel = f"{src_dir}/doc_{uuid.uuid4().hex[:8]}.bin"
    with open(rel, "wb") as f:
        f.write(content)
    doc = SourceDocument(project_id=project_id, filename=file.filename,
                         content_text=text, file_path=os.path.relpath(rel, STORAGE_ROOT).replace("\\", "/"),
                         char_count=len(text))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(project_id: int, db: Session = Depends(get_db)) -> list[SourceDocument]:
    _check_project(db, project_id)
    return db.query(SourceDocument).filter_by(project_id=project_id).all()


@router.get("/{document_id}", response_model=DocumentContentOut)
def get_document(project_id: int, document_id: int,
                 db: Session = Depends(get_db)) -> DocumentContentOut:
    _check_project(db, project_id)
    doc = db.get(SourceDocument, document_id)
    if not doc or doc.project_id != project_id:
        raise HTTPException(404, "문서를 찾을 수 없습니다.")
    return DocumentContentOut(
        id=doc.id, project_id=doc.project_id, filename=doc.filename,
        char_count=doc.char_count or 0, created_at=doc.created_at,
        content_text=doc.content_text,
    )
