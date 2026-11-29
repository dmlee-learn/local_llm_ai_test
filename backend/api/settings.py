"""LLM 설정 관리 API — Web UI에서 저장/조회."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..config import get_llm_config, get_llm_config_sources, update_llm_config

router = APIRouter(prefix="/settings", tags=["settings"])


class LLMSettingsIn(BaseModel):
    """설정 저장 요청 — None인 필드는 기존 값 유지."""

    api_base: str | None = Field(None, description="OpenAI 호환 API base URL (예: http://localhost:1234/v1)")
    api_key: str | None = Field(None, description="API 키. 빈 문자열이면 삭제")
    model: str | None = Field(None, description="모델 이름")


@router.get("/llm", response_model=dict)
def get_llm_settings() -> dict:
    """현재 유효한 LLM 설정을 반환 (config.json > env > 기본값)."""
    cfg = get_llm_config()
    return {
        "api_base": cfg["api_base"],
        # 키는 마스킹해서만 노출 (**** 뒤 4자리)
        "api_key_masked": ("****" + cfg["api_key"][-4:]) if len(cfg["api_key"]) > 4 else "",
        "model": cfg["model"],
        # 각 값이 config.json / env / 기본값 중 어디에서 왔는지 (UI 안내용)
        "source": get_llm_config_sources(),
    }


@router.put("/llm", response_model=dict)
def put_llm_settings(payload: LLMSettingsIn) -> dict:
    """LLM 설정을 저장 (backend/config.json). 다음 요청부터 즉시 반영."""
    patch = payload.model_dump(exclude_none=True)
    return update_llm_config(patch)
