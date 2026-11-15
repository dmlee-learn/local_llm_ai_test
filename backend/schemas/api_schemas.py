"""API 요청/응답 스키마.

story_schemas.py(LLM 출력 검증용)와 분리 — API 경계는 ORM 모델 필드명과 정렬한다.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------------- projects
class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    status: str
    created_at: datetime


# ---------------------------------------------------------------- documents
class DocumentCreate(BaseModel):
    text: str


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    filename: Optional[str] = None
    char_count: int
    created_at: datetime


# ---------------------------------------------------------------- bible
class AnalyzeRequest(BaseModel):
    text: Optional[str] = None          # 생략 시 등록된 원작 문서 사용
    analysis: Optional[dict] = None     # 이전에 분석한 결과 재사용 (LLM 스킵)


class BibleOut(BaseModel):
    """캐릭터/세계관 설정의 통합 출력."""

    id: int
    entity_type: str                    # character / world_setting
    name: Optional[str] = None          # 캐릭터명 (world_setting은 None)
    character_code: Optional[str] = None
    version: int
    status: str
    content: dict[str, Any]

    @classmethod
    def from_character(cls, c) -> "BibleOut":
        return cls(id=c.id, entity_type="character", name=c.name,
                   character_code=c.character_code, version=c.version,
                   status=c.status, content=c.content or {})

    @classmethod
    def from_world(cls, w) -> "BibleOut":
        return cls(id=w.id, entity_type="world_setting", name=None,
                   character_code=None, version=w.version,
                   status=w.status, content=w.content or {})


# ---------------------------------------------------------------- script
class ScriptRequest(BaseModel):
    synopsis: str                       # 줄거리 텍스트 (episodes 생략 시 LLM 분해)
    episodes: Optional[list[dict]] = None  # 이전에 분해한 결과 재사용


class SceneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: int
    title: Optional[str] = None
    location: Optional[str] = None
    time_of_day: Optional[str] = None
    summary: Optional[str] = None


class ShotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: int
    camera: Optional[str] = None
    action: Optional[str] = None
    character_codes: list[str] = []


class ScriptOut(BaseModel):
    """에피소드 + 장면 + 컷."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    number: int
    title: Optional[str] = None
    summary: Optional[str] = None
    scenes: list[SceneOut] = []


# ---------------------------------------------------------------- generate
class GenerateRequest(BaseModel):
    shot_id: int
    kind: str                           # image / video
    width: int = 1024
    height: int = 576


class GenerateOut(BaseModel):
    job_id: int
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None


# ---------------------------------------------------------------- approvals
class ApprovalCreate(BaseModel):
    entity_type: str                    # world_setting/character/scene/shot/prompt/asset
    entity_id: int
    version: Optional[int] = None
    decision: str                       # APPROVED / REJECTED / REVISION
    comment: Optional[str] = None


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    entity_type: str
    entity_id: int
    version: Optional[int] = None
    decision: str
    comment: Optional[str] = None
    approved_by: str
    created_at: datetime
