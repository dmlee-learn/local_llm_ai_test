"""결과물 저장: storage/projects/{pid}/assets/ 에 파일 저장."""
from __future__ import annotations

import os
import uuid
from pathlib import Path


def save_asset(storage_root: str, project_id: int, kind: str,
                data: bytes | None = None, url: str | None = None) -> str:
    """data(바이트) 또는 url(원본 URL 참조) 중 하나로 저장. 상대 경로 반환."""
    base = Path(storage_root) / "projects" / str(project_id) / "assets" / kind
    base.mkdir(parents=True, exist_ok=True)
    rel = f"{base}/asset_{uuid.uuid4().hex[:12]}.bin"
    if data is not None:
        with open(rel, "wb") as f:
            f.write(data)
    elif url:
        # 외부 URL은 파일 복제 대신 참조만 기록 (ComfyUI 서버에서 서빙 중일 때)
        with open(rel + ".url", "w", encoding="utf-8") as f:
            f.write(url)
    else:
        raise ValueError("data 또는 url 중 하나가 필요합니다.")
    return os.path.relpath(rel, storage_root).replace("\\", "/")
