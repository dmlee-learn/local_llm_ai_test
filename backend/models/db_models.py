"""핵심 테이블 정의 (agents.md 6번 항목).

- 설정(world_settings, characters)은 버전 관리: 수정 시 덮어쓰기 금지, 새 버전 생성.
- 모든 설정 항목에 provenance(SOURCE/INFERRED/GENERATED/USER_APPROVED)를 붙인다.
- 승인 여부와 생성 작업 상태는 별도 테이블(approvals / jobs)로 분리 관리한다.
"""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


DEFAULT_STYLE_PRESETS: list[dict] = [
    {"id": "live_action", "name": "실사", "prompt": "Photorealistic, raw photo, shot on 35mm lens, realistic skin texture, natural lighting, cinematic live-action footage"},
    {"id": "anime", "name": "만화", "prompt": "anime style, Japanese animation, cel shaded, vibrant colors, hand-drawn illustration, Studio Ghibli style"},
]


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT")  # DRAFT/IN_PROGRESS/DONE
    style: Mapped[str | None] = mapped_column(String(64), default=None)  # 선택된 스타일 프리셋 id
    style_presets: Mapped[list] = mapped_column(JSON, default=list)  # [{id, name, prompt}]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    documents: Mapped[list[SourceDocument]] = relationship(back_populates="project", cascade="all, delete-orphan")


class SourceDocument(Base):
    """원작 파일 또는 텍스트 줄거리."""
    __tablename__ = "source_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    filename: Mapped[str | None] = mapped_column(String(255), default=None)   # 파일 업로드 시
    content_text: Mapped[str | None] = mapped_column(Text, default=None)     # 텍스트 줄거리 입력 시
    file_path: Mapped[str | None] = mapped_column(String(512), default=None)  # storage/projects/{pid}/sources/...
    char_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    project: Mapped[Project] = relationship(back_populates="documents")


class WorldSetting(Base):
    """세계관 설정 — 버전 관리 (version 1, 2, ...)."""
    __tablename__ = "world_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)   # world_settings 스키마 (provenance 포함)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT")  # DRAFT/REVIEW/APPROVED/REJECTED/REVISION
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Character(Base):
    """캐릭터 마스터 — 버전 관리."""
    __tablename__ = "characters"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    character_code: Mapped[str] = mapped_column(String(32), nullable=False)  # CHAR_001 (프로젝트 내 고유)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)  # character 스키마 (provenance 포함)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Episode(Base):
    __tablename__ = "episodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    scenes: Mapped[list[Scene]] = relationship(back_populates="episode", cascade="all, delete-orphan")


class Scene(Base):
    """1개 장면은 여러 컷(Shot)으로 구성된다."""
    __tablename__ = "scenes"

    id: Mapped[int] = mapped_column(primary_key=True)
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id"), nullable=False, index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), default=None)
    location: Mapped[str | None] = mapped_column(String(255), default=None)
    time_of_day: Mapped[str | None] = mapped_column(String(64), default=None)
    summary: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    episode: Mapped[Episode] = relationship(back_populates="scenes")
    shots: Mapped[list[Shot]] = relationship(back_populates="scene", cascade="all, delete-orphan")


class Shot(Base):
    __tablename__ = "shots"

    id: Mapped[int] = mapped_column(primary_key=True)
    scene_id: Mapped[int] = mapped_column(ForeignKey("scenes.id"), nullable=False, index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    camera: Mapped[dict | None] = mapped_column(JSON, default=None)   # {shot_size, angle, movement}
    action: Mapped[str | None] = mapped_column(Text, default=None)     # 연기/감정 지시
    character_codes: Mapped[list] = mapped_column(JSON, default=list)  # ["CHAR_001", ...]
    image_prompt_id: Mapped[int | None] = mapped_column(ForeignKey("prompts.id"), default=None)
    video_prompt_id: Mapped[int | None] = mapped_column(ForeignKey("prompts.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    scene: Mapped[Scene] = relationship(back_populates="shots")


class Asset(Base):
    """생성 결과물 (이미지/영상). 어떤 설정 버전으로 만들었는지 추적 가능해야 한다."""
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    shot_id: Mapped[int | None] = mapped_column(ForeignKey("shots.id"), default=None)
    character_code: Mapped[str | None] = mapped_column(String(32), default=None)  # CHAR_001 (캐릭터 기준 이미지)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # image / video
    file_path: Mapped[str | None] = mapped_column(String(512), default=None)
    source_version: Mapped[dict | None] = mapped_column(JSON, default=None)
    # 예: {"character": {"CHAR_001": 3}, "world_setting": 2} — 생성 시점 설정 버전 스냅샷
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Prompt(Base):
    """프롬프트 원문 + 버전 (Flux/Wan 등)."""
    __tablename__ = "prompts"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    shot_id: Mapped[int | None] = mapped_column(ForeignKey("shots.id"), default=None)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # image / video
    model_family: Mapped[str] = mapped_column(String(32), default="flux")  # flux / wan
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Job(Base):
    """생성 작업 — 비동기 처리, 실패 시 입력값·오류 로그 보존해 재실행 가능."""
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # image / video / analyze ...
    status: Mapped[str] = mapped_column(String(32), default="PENDING")  # PENDING/RUNNING/SUCCEEDED/FAILED
    input_payload: Mapped[dict | None] = mapped_column(JSON, default=None)   # 재실행용 입력 스냅샷
    result: Mapped[dict | None] = mapped_column(JSON, default=None)
    error_log: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ApprovalRecord(Base):
    """승인 이력 — 승인 여부와 생성 작업 상태는 별도 관리."""
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)  # world_setting/character/scene/shot/prompt/asset
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    version: Mapped[int | None] = mapped_column(Integer, default=None)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)  # APPROVED / REJECTED / REVISION
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    approved_by: Mapped[str] = mapped_column(String(128), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def latest_version(db, model, project_id: int, *filters):
    """해당 프로젝트의 최신 버전 설정을 반환 (filters: e.g. Character.character_code == 'CHAR_001')."""
    q = db.query(model).filter(model.project_id == project_id)
    for f in filters:
        q = q.filter(f)
    return q.order_by(model.version.desc(), model.id.desc()).first()


def next_version(db, model, project_id: int, *filters) -> int:
    cur = latest_version(db, model, project_id, *filters)
    return (cur.version + 1) if cur else 1
