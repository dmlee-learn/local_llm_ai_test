"""자재(이미지/영상) 파일 서빙 — 저장된 결과물을 웹에서 미리보기/다운로드."""
from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import STORAGE_ROOT
from ..database import get_db
from ..models.db_models import Asset, Project

router = APIRouter(prefix="/assets", tags=["assets"])


def _asset_path(asset: Asset) -> Path:
    return Path(STORAGE_ROOT) / asset.file_path


def _mime(kind: str, file_path: str) -> str:
    ext = Path(file_path).suffix.lower() or (".bin" if kind == "image" else ".mp4")
    if kind == "video":
        return mimetypes.guess_type("x" + ext)[0] or "video/mp4"
    return mimetypes.guess_type("x" + ext)[0] or "image/png"


@router.get("/{asset_id}")
def serve_asset(asset_id: int, download: bool = False, db: Session = Depends(get_db)) -> FileResponse:
    """저장된 자재 파일을 서빙한다 (미리보기/다운로드)."""
    asset = db.get(Asset, asset_id)
    if not asset or not asset.file_path:
        raise HTTPException(404, "자재를 찾을 수 없습니다.")
    if not db.get(Project, asset.project_id):
        raise HTTPException(404, "자재를 찾을 수 없습니다.")
    path = _asset_path(asset)
    if not path.is_file():
        raise HTTPException(404, "파일은 존재하지 않습니다. (외부 URL 참조 또는 삭제됨)")
    disposition = "attachment" if download else "inline"
    filename = path.name if download else None
    return FileResponse(path, media_type=_mime(asset.kind, asset.file_path),
                        filename=filename, content_disposition_type=disposition)