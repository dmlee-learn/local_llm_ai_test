"""LLM / ComfyUI 설정 관리 API — Web UI에서 저장/조회."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..config import (
    get_comfyui_config,
    get_comfyui_config_sources,
    get_llm_config,
    get_llm_config_sources,
    update_comfyui_config,
    update_llm_config,
)

router = APIRouter(prefix="/settings", tags=["settings"])


class LLMSettingsIn(BaseModel):
    """설정 저장 요청 — None인 필드는 기존 값 유지."""

    api_base: str | None = Field(None, description="OpenAI 호환 API base URL (예: http://localhost:1234/v1)")
    api_key: str | None = Field(None, description="API 키. 빈 문자열이면 삭제")
    model: str | None = Field(None, description="모델 이름")


class ComfyUISettingsIn(BaseModel):
    base_url: str | None = Field(None, description="ComfyUI 서버 base URL (예: http://127.0.0.1:8188)")


@router.get("/llm", response_model=dict)
def get_llm_settings() -> dict:
    """현재 유효한 LLM 설정을 반환 (config.json > env > 기본값)."""
    cfg = get_llm_config()
    return {
        "api_base": cfg["api_base"],
        "api_key_masked": ("****" + cfg["api_key"][-4:]) if len(cfg["api_key"]) > 4 else "",
        "model": cfg["model"],
        "source": get_llm_config_sources(),
    }


@router.put("/llm", response_model=dict)
def put_llm_settings(payload: LLMSettingsIn) -> dict:
    """LLM 설정을 저장 (backend/config.json). 다음 요청부터 즉시 반영."""
    patch = payload.model_dump(exclude_none=True)
    return update_llm_config(patch)


@router.get("/comfyui", response_model=dict)
def get_comfyui_settings() -> dict:
    cfg = get_comfyui_config()
    return {
        "base_url": cfg["base_url"],
        "source": get_comfyui_config_sources(),
    }


@router.put("/comfyui", response_model=dict)
def put_comfyui_settings(payload: ComfyUISettingsIn) -> dict:
    patch = payload.model_dump(exclude_none=True)
    return update_comfyui_config(patch)
