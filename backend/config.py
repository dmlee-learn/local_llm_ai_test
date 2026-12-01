"""애플리케이션 설정 (backend/config.json > env > 기본값).

LLM 설정은 런타임에 변경 가능: Web UI에서 저장하면 `backend/config.json`에
기록되고, 다음 요청부터 즉시 반영된다(재시작 불필요).
저장된 값이 env 변수보다 우선하므로, UI에서 키를 바꾸면 바로 그 키가 사용된다.
(env 변수는 최초 배포용 기본값 역할만 한다.)
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

# ---------------------------------------------------------------- Storage
STORAGE_ROOT = Path(os.environ.get("STORAGE_ROOT", str(Path(__file__).resolve().parent.parent / "storage")))
DB_PATH = STORAGE_ROOT / "app.db"
# 운영에서는 env DATABASE_URL로 PostgreSQL 등으로 교체 가능
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip() or f"sqlite:///{DB_PATH}"

# ---------------------------------------------------------------- LLM (OpenAI 호환)
DEFAULT_LLM_API_BASE = "http://localhost:1234/v1"
DEFAULT_LLM_MODEL = "local-model"

# 런타임 설정 파일 — API 키를 포함하므로 .gitignore 대상
SETTINGS_FILE = Path(__file__).resolve().parent / "config.json"


def _load_file_settings() -> dict:
    """backend/config.json을 읽는다. 없거나 손상되면 {} 반환."""
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _resolve(key: str, env_name: str, default: str) -> tuple[str, str]:
    """(값, 출처)를 반환한다. 우선순위: config.json > env > 기본값."""
    file_cfg = _load_file_settings().get("llm")
    if not isinstance(file_cfg, dict):
        file_cfg = {}
    file_val = str(file_cfg.get(key) or "").strip()
    if file_val:
        return file_val, "file"
    env_val = _env(env_name)
    if env_val:
        return env_val, "env"
    return default, "default"


def get_llm_config() -> dict:
    """유효한 LLM 설정을 반환한다.

    우선순위: backend/config.json > env 변수 > 기본값.
    매 호출마다 파일을 다시 읽으므로 Web UI 변경이 재시작 없이 즉시 반영된다.
    (LLMService는 요청마다 생성되므로 이 함수가 단일 소스 오브 트루스다.)
    """
    return {key: _resolve(key, f"LLM_{key.upper()}", default)[0] for key, default in (
        ("api_base", DEFAULT_LLM_API_BASE),
        ("api_key", ""),
        ("model", DEFAULT_LLM_MODEL),
    )}


def get_llm_config_sources() -> dict:
    """각 LLM 설정 값의 출처를 반환한다. ("file" | "env" | "default")"""
    return {key: _resolve(key, f"LLM_{key.upper()}", default)[1] for key, default in (
        ("api_base", DEFAULT_LLM_API_BASE),
        ("api_key", ""),
        ("model", DEFAULT_LLM_MODEL),
    )}


def update_llm_config(patch: dict) -> dict:
    """backend/config.json의 llm 섹션에 주어진 필드를 병합하고 유효 설정을 반환한다.

    - 생략된 키는 그대로 유지, 빈 문자열은 해당 값을 삭제(예: api_key="" → 키 지움).
    - 원자적 쓰기 (임시 파일 + os.replace)로 손상 방지.
    """
    data = _load_file_settings()
    llm_cfg = data.get("llm")
    if not isinstance(llm_cfg, dict):
        llm_cfg = {}
    for key in ("api_base", "api_key", "model"):
        if key in patch:
            value = str(patch[key] or "").strip()
            if value:
                llm_cfg[key] = value
            else:
                llm_cfg.pop(key, None)
    data["llm"] = llm_cfg

    fd, tmp_path = tempfile.mkstemp(dir=str(SETTINGS_FILE.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, SETTINGS_FILE)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return get_llm_config()


# ---------------------------------------------------------------- ComfyUI
DEFAULT_COMFYUI_BASE_URL = "http://127.0.0.1:8188"


def _resolve_comfyui(key: str, env_name: str, default: str) -> tuple[str, str]:
    file_cfg = _load_file_settings().get("comfyui")
    if not isinstance(file_cfg, dict):
        file_cfg = {}
    file_val = str(file_cfg.get(key) or "").strip()
    if file_val:
        return file_val, "file"
    env_val = _env(env_name)
    if env_val:
        return env_val, "env"
    return default, "default"


def get_comfyui_config() -> dict:
    """유효한 ComfyUI 설정. 매 호출마다 파일 재읽기로 UI 변경 즉시 반영."""
    return {key: _resolve_comfyui(key, f"COMFYUI_{key.upper()}", default)[0] for key, default in (
        ("base_url", DEFAULT_COMFYUI_BASE_URL),
    )}


def get_comfyui_config_sources() -> dict:
    return {key: _resolve_comfyui(key, f"COMFYUI_{key.upper()}", default)[1] for key, default in (
        ("base_url", DEFAULT_COMFYUI_BASE_URL),
    )}


def update_comfyui_config(patch: dict) -> dict:
    data = _load_file_settings()
    comfy_cfg = data.get("comfyui")
    if not isinstance(comfy_cfg, dict):
        comfy_cfg = {}
    for key in ("base_url",):
        if key in patch:
            value = str(patch[key] or "").strip()
            if value:
                comfy_cfg[key] = value
            else:
                comfy_cfg.pop(key, None)
    data["comfyui"] = comfy_cfg

    fd, tmp_path = tempfile.mkstemp(dir=str(SETTINGS_FILE.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, SETTINGS_FILE)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return get_comfyui_config()

# ---------------------------------------------------------------- CORS
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]