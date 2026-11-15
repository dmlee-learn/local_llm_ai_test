"""프롬프트 에이전트 (agents.md 5번): 컷 -> 이미지/영상 프롬프트 생성."""
from __future__ import annotations

import json

from ..services.llm_service import LLMService

SYSTEM_PROMPT = """너는 AI 영상 생성 프롬프트 전문가다.
주어진 컷 정보와 캐릭터 바이블, 세계관을 바탕으로 영문 프롬프트를 작성하라. JSON만 응답하라.
{
  "image_prompt": "첫 프레임용 이미지 프롬프트 (인물 외형+장소+조명+분위기+카메라, 400자 이내)",
  "video_prompt": "영상 모션 프롬프트 (카메라 움직임+연기/액션, 250자 이내)"
}
규칙:
- image_prompt에는 캐릭터 visual_identity를 그대로 포함해 인물 일관성을 유지한다.
- world_setting_summary의 시대/분위기를 반영한다.
- negative 요소(문자, 워터마크, 변형된 손 등)는 video_prompt에 "no text, no watermark"로 명시한다."""


def make_prompts(llm: LLMService, shot: dict, character_bibles: list[dict],
                 world_summary: str) -> tuple[str, str]:
    """1개 컷의 (image_prompt, video_prompt) 생성.
    character_bibles: [{name, visual_identity, ...}] — 해당 컷에 등장하는 캐릭터만 전달."""
    user = json.dumps({
        "shot": shot,
        "characters": character_bibles,
        "world_setting_summary": world_summary,
    }, ensure_ascii=False, indent=2)
    data = llm.chat_json(SYSTEM_PROMPT, user, temperature=0.3)
    return data.get("image_prompt", ""), data.get("video_prompt", "")
