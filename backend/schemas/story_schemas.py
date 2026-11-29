"""LLM 출력 검증용 Pydantic 스키마.

원칙: LLM 출력은 저장 전 반드시 이 스키마로 검증한다 (agents.md 12번).
모든 설정 항목에 provenance 필드가 필수이다.
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Provenance(str, Enum):
    SOURCE = "SOURCE"            # 원작에 명시된 사실
    INFERRED = "INFERRED"        # AI가 원작에서 추론한 내용
    GENERATED = "GENERATED"      # AI가 새로 창작한 설정
    USER_APPROVED = "USER_APPROVED"  # 사용자가 최종 확정한 설정


class ProvenanceField(BaseModel):
    """값 + 출처를 한 쌍으로 관리."""
    value: Any = None
    provenance: Provenance = Provenance.GENERATED


# ---------------------------------------------------------------- story
class CharacterOutline(BaseModel):
    name: str
    role: str | None = None                      # protagonist / antagonist / supporting ...
    brief: str | None = None
    relationships: list[dict[str, Any]] = Field(default_factory=list)  # [{"target": "...", "relation": "..."}]


class EpisodeOutline(BaseModel):
    number: int
    title: str
    summary: str | None = None


class StorySettings(BaseModel):
    """Story Agent 출력 — 작품 설정 JSON."""
    title: str
    genre: list[str] = Field(default_factory=list)
    synopsis: str
    themes: list[str] = Field(default_factory=list)
    setting_era: ProvenanceField | None = None
    tone: str | None = None
    characters: list[CharacterOutline] = Field(default_factory=list)
    episodes: list[EpisodeOutline] = Field(default_factory=list)


# ---------------------------------------------------------------- character
class Appearance(BaseModel):
    age: Any | None = None
    hair: str | None = None
    eyes: str | None = None
    face_shape: str | None = None
    height_build: str | None = None
    distinguishing_features: list[str] = Field(default_factory=list)


class Personality(BaseModel):
    traits: list[str] = Field(default_factory=list)
    speech_style: str | None = None
    motivation: str | None = None


class Outfit(BaseModel):
    description: str
    provenance: Provenance = Provenance.GENERATED


class CharacterBible(BaseModel):
    """Character Agent 출력 — character 스키마."""
    name: str
    role: str | None = None
    appearance: Appearance = Field(default_factory=Appearance)
    personality: Personality = Field(default_factory=Personality)
    default_outfit: Outfit = Field(default_factory=lambda: Outfit(description=""))
    visual_constraints: list[str] = Field(default_factory=list)  # "얼굴형 유지" 등


# ---------------------------------------------------------------- world
class LocationSetting(BaseModel):
    name: str
    description: str | None = None
    lighting_color_rules: str | None = None
    provenance: Provenance = Provenance.GENERATED


class WorldSettings(BaseModel):
    """World Agent 출력 — world_settings 스키마."""
    era: ProvenanceField | None = None
    atmosphere: str | None = None
    color_palette: list[str] = Field(default_factory=list)
    lighting_rules: str | None = None
    architecture_style: str | None = None
    props: list[str] = Field(default_factory=list)
    locations: list[LocationSetting] = Field(default_factory=list)


# ---------------------------------------------------------------- director / production
class CameraSetup(BaseModel):
    shot_size: str | None = None   # wide / medium / close-up ...
    angle: str | None = None       # eye-level / low-angle ...
    movement: str | None = None    # static / pan / dolly ...


class ScenePlan(BaseModel):
    number: int
    title: str | None = None
    location: str | None = None
    time_of_day: str | None = None
    summary: str | None = None
    shots: list[ShotPlan] = Field(default_factory=list)


class ShotPlan(BaseModel):
    number: int
    camera: CameraSetup = Field(default_factory=CameraSetup)
    action: str | None = None
    character_codes: list[str] = Field(default_factory=list)


ScenePlan.model_rebuild()
