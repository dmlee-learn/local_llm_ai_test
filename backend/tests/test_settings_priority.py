"""LLM 설정 우선순위 테스트 — 저장된 값(config.json)이 환경 변수보다 우선해야 한다.

우선순위: 저장된 값 > 환경 변수 > 기본값 (backend/config.py 의 get_llm_config)
"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


@pytest.fixture()
def client(monkeypatch):
    """결정적 테스트 환경: 실제 config.json을 백업/복원하고 env 변수를 고정한다."""
    backup_text = CONFIG_PATH.read_text(encoding="utf-8") if CONFIG_PATH.exists() else None

    # 1) env 변수를 알려진 값으로 고정
    monkeypatch.setenv("LLM_API_BASE", "http://env-host/v1")
    monkeypatch.setenv("LLM_MODEL", "env-model")
    monkeypatch.setenv("LLM_API_KEY", "env-key-0000")

    # 2) 저장된 LLM 값을 비워 env 변수가 현재 출처가 되도록 초기화
    data = json.loads(backup_text) if backup_text is not None else {}
    data.pop("llm", None)
    CONFIG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    from backend.main import app

    with TestClient(app) as c:
        yield c

    # 3) 원래 config.json 복원 (사용자 설정 보호)
    if backup_text is not None:
        CONFIG_PATH.write_text(backup_text, encoding="utf-8")
    elif CONFIG_PATH.exists():
        CONFIG_PATH.unlink()


def test_saved_api_key_overrides_env(client):
    from backend.config import get_llm_config

    # 초기 상태: env 변수가 출처
    assert get_llm_config()["api_key"] == "env-key-0000"

    r = client.get("/api/settings/llm")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["source"]["api_key"] == "env"
    assert body["api_base"] == "http://env-host/v1"

    # 설정 API로 새 API 키 저장 (PUT 응답은 유효한 설정 dict)
    r = client.put("/api/settings/llm", json={"api_key": "file-key-9999"})
    assert r.status_code == 200, r.text
    assert r.json()["api_key"] == "file-key-9999"

    # GET은 마스킹된 키와 출처를 보여준다
    body = client.get("/api/settings/llm").json()
    assert body["source"]["api_key"] == "file"
    assert body["api_key_masked"].endswith("9999")

    # 다음 LLM 요청은 저장된 키를 사용 (env 변수 무시)
    cfg = get_llm_config()
    assert cfg["api_key"] == "file-key-9999"
    # 변경하지 않은 필드는 여전히 env에서 공급
    assert cfg["api_base"] == "http://env-host/v1"
    assert cfg["model"] == "env-model"


def test_saved_all_fields_override_env(client):
    r = client.put(
        "/api/settings/llm",
        json={"api_base": "http://file-host/v1", "model": "file-model", "api_key": "file-key-1234"},
    )
    assert r.status_code == 200, r.text
    assert r.json() == {
        "api_base": "http://file-host/v1",
        "model": "file-model",
        "api_key": "file-key-1234",
    }

    from backend.config import get_llm_config

    cfg = get_llm_config()
    assert (cfg["api_base"], cfg["model"], cfg["api_key"]) == (
        "http://file-host/v1",
        "file-model",
        "file-key-1234",
    )


def test_legacy_route_also_works(client):
    """레거시 웹 UI용 /settings/llm 라우트도 동일하게 동작해야 한다."""
    r = client.get("/settings/llm")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "api_base" in body and "source" in body
