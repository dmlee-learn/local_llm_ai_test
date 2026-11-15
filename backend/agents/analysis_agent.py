"""원작 분석 에이전트 (agents.md 2번): 소설/줄거리 -> 세계관 + 캐릭터 추출."""
from __future__ import annotations

import json

from ..services.llm_service import LLMService

SYSTEM_PROMPT = """너는 AI 드라마 제작을 위한 원작 분석 전문가다.
주어진 소설 또는 줄거리를 분석해 다음 JSON 구조로만 응답하라. 다른 텍스트를 덧붙이지 마라.
{
  "world_settings": {
    "era": {"value": "...", "provenance": "SOURCE|INFERRED"},
    "location": {"value": "...", "provenance": "SOURCE|INFERRED"},
    "atmosphere": {"value": "...", "provenance": "SOURCE|INFERRED"},
    "rules": {"value": ["..."], "provenance": "SOURCE|INFERRED"}
  },
  "characters": [
    {
      "name": "...",
      "role": "주인공|조연|반대역|단역",
      "age_range": "...",
      "appearance": {"value": "외형 묘사(의상/체형/표정 포함)", "provenance": "SOURCE|INFERRED"},
      "personality": {"value": "...", "provenance": "SOURCE|INFERRED"},
      "motivation": {"value": "...", "provenance": "SOURCE|INFERRED"}
    }
  ]
}
규칙:
- 원문에 명시된 정보는 provenance를 SOURCE로, 추론한 정보는 INFERRED로 표기한다.
- appearance는 이미지 생성에 쓰이므로 구체적 외형 묘사여야 한다.
- 캐릭터는 등장 빈도와 중요도로 최대 12명까지 추출하라."""


def analyze_source(llm: LLMService, text: str) -> dict:
    """원작 텍스트를 분석해 {world_settings, characters} 반환. 원문은 분할 처리."""
    chunks = _split_text(text, max_chars=24000)
    merged_chars: dict[str, dict] = {}
    world: dict | None = None
    for i, chunk in enumerate(chunks):
        user = f"원작 부분 {i + 1}/{len(chunks)}:\n\n{chunk}"
        data = llm.chat_json(SYSTEM_PROMPT, user, temperature=0.2)
        if world is None:
            world = data.get("world_settings", {})
        for c in data.get("characters", []):
            name = c.get("name")
            if not name:
                continue
            if name not in merged_chars:
                merged_chars[name] = c
            else:
                _merge_character(merged_chars[name], c)
    return {"world_settings": world or {}, "characters": list(merged_chars.values())}


def _split_text(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks = []
    while text:
        cut = text.rfind("\n", 0, max_chars)
        if cut < max_chars // 2:
            cut = max_chars
        chunks.append(text[:cut])
        text = text[cut:]
    return chunks


def _merge_character(base: dict, new: dict) -> None:
    for key in ("appearance", "personality", "motivation"):
        if isinstance(new.get(key), dict) and base.get(key):
            old_val = base[key].get("value")
            new_val = new[key]["value"]
            if new_val and new_val not in str(old_val):
                base[key] = {"value": f"{old_val} / {new_val}", "provenance": "INFERRED"}
