"""연속성 검수 결과 스키마 (LLM 출력 검증용)."""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ContinuityIssue(BaseModel):
    """단일 불일치 항목."""

    category: str = Field(description="face/outfit/prop/lighting/space 중 하나")
    severity: str = Field(default="minor", description="critical/major/minor")
    character: str | None = Field(default=None, description="관련 캐릭터명 (해당 시)")
    description: str = Field(description="불일치 내용")
    suggestion: str = Field(default="", description="수정 제안")

    @field_validator("category")
    @classmethod
    def _valid_category(cls, v: str) -> str:
        allowed = {"face", "outfit", "prop", "lighting", "space"}
        v = v.strip().lower()
        return v if v in allowed else "prop"

    @field_validator("severity")
    @classmethod
    def _valid_severity(cls, v: str) -> str:
        allowed = {"critical", "major", "minor"}
        v = v.strip().lower()
        return v if v in allowed else "minor"


class ContinuityResult(BaseModel):
    """연속성 검수 전체 결과."""

    consistent: bool = Field(description="크게 문제 없으면 true")
    summary: str = Field(default="", description="검수 결과 요약")
    issues: list[ContinuityIssue] = Field(default_factory=list)

    @property
    def issue_count(self) -> int:
        return len(self.issues)