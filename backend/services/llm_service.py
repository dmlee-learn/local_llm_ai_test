"""LLM 서비스 — OpenAI 호환 API 클라이언트."""
from __future__ import annotations

import json
import re

import httpx

from .. import config


class LLMNotConfiguredError(RuntimeError):
    """LLM이 설정되지 않은 경우(API 키 없음) 발생."""


class LLMService:
    def __init__(self, api_base=None, api_key=None, model=None, timeout=300.0):
        cfg = config.get_llm_config()  # env > backend/config.json (Web UI) > 기본값 — 재시작 없이 반영
        self.api_base = (api_base or cfg["api_base"]).rstrip("/")
        self.api_key = api_key if api_key is not None else cfg["api_key"]
        self.model = model or cfg["model"]
        self.timeout = timeout

    def chat_json(self, system_prompt: str, user_prompt: str, temperature=0.7) -> dict:
        """Chat completion → 응답에서 JSON을 파싱해 반환."""
        if not self.api_key:
            raise LLMNotConfiguredError(
                "LLM API 키가 설정되어 있지 않습니다. Web UI(http://localhost:8000/) 또는 env 변수로 api_base/api_key/model을 설정하세요."
            )
        resp = httpx.post(
            f"{self.api_base}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"]

        # markdown 코드 펜스가 있으면 제거
        m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if m:
            text = m.group(1)
        return json.loads(text.strip())