"""LLM 출력 검증용 Pydantic 스키마.

원칙: LLM 출력은 저장 전 반드시 이 스키마로 검증한다 (agents.md 12번).
모든 설정 항목에 provenance 필드가 필수이다.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Optional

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
    role: Optional[str] = None                      # protagonist / antagonist / supporting ...
    brief: Optional[str] = None
    relationships: list[dict[str, Any]] = Field(default_factory=list)  # [{"target": "...", "relation": "..."}]


class EpisodeOutline(BaseModel):
    number: int
    title: str
    summary: Optional[str] = None


class StorySettings(BaseModel):
    """Story Agent 출력 — 작품 설정 JSON."""
    title: str
    genre: list[str] = Field(default_factory=list)
    synopsis: str
    themes: list[str] = Field(default_factory=list)
    setting_era: Optional[ProvenanceField] = None
    tone: Optional[str] = None
    characters: list[CharacterOutline] = Field(default_factory=list)
    episodes: list[EpisodeOutline] = Field(default_factory=list)


# ---------------------------------------------------------------- character
class Appearance(BaseModel):
    age: Optional[Any] = None
    hair: Optional[str] = None
    eyes: Optional[str] = None
    face_shape: Optional[str] = None
    height_build: Optional[str] = None
    distinguishing_features: list[str] = Field(default_factory=list)


class Personality(BaseModel):
    traits: list[str] = Field(default_factory=list)
    speech_style: Optional[str] = None
    motivation: Optional[str] = None


class Outfit(BaseModel):
    description: str
    provenance: Provenance = Provenance.GENERATED


class CharacterBible(BaseModel):
    """Character Agent 출력 — character 스키마."""
    name: str
    role: Optional[str] = None
    appearance: Appearance = Field(default_factory=Appearance)
    personality: Personality = Field(default_factory=Personality)
    default_outfit: Outfit = Field(default_factory=lambda: Outfit(description=""))
    visual_constraints: list[str] = Field(default_factory=list)  # "얼굴형 유지" 등


# ---------------------------------------------------------------- world
class LocationSetting(BaseModel):
    name: str
    description: Optional[str] = None
    lighting_color_rules: Optional[str] = None
    provenance: Provenance = Provenance.GENERATED


class WorldSettings(BaseModel):
    """World Agent 출력 — world_settings 스키마."""
    era: Optional[ProvenanceField] = None
    atmosphere: Optional[str] = None
    color_palette: list[str] = Field(default_factory=list)
    lighting_rules: Optional[str] = None
    architecture_style: Optional[str] = None
    props: list[str] = Field(default_factory=list)
    locations: list[LocationSetting] = Field(default_factory=list)


# ---------------------------------------------------------------- director / production
class CameraSetup(BaseModel):
    shot_size: Optional[str] = None   # wide / medium / close-up ...
    angle: Optional[str] = None       # eye-level / low-angle ...
    movement: Optional[str] = None    # static / pan / dolly ...


class ScenePlan(BaseModel):
    number: int
    title: Optional[str] = None
    location: Optional[str] = None
    time_of_day: Optional[str] = None
    summary: Optional[str] = None
    shots: list["ShotPlan"] = Field(default_factory=list)


class ShotPlan(BaseModel):
    number: int
    camera: CameraSetup = Field(default_factory=CameraSetup)
    action: Optional[str] = None
    character_codes: list[str] = Field(default_factory=list)


ScenePlan.model_rebuild()
