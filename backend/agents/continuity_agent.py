"""연속성 검수 에이전트 (agents.md Phase 2): 생성된 프롬프트를 저장된 바이블과 대조."""
from __future__ import annotations

import json

from ..schemas.continuity_schemas import ContinuityIssue, ContinuityResult
from ..services.llm_service import LLMService

SYSTEM_PROMPT = """너는 AI 영상 제작의 연속성(일관성) 검수 전문가다.
주어진 컷의 이미지/영상 프롬프트를 저장된 캐릭터 바이블(외형·의상·시각 제약)과 세계관(조명·색상·공간 규칙)과 대조해
불일치·누락을 찾아라. 캐릭터 외형이 바이블과 어긋나거나, 의상/소품이 설정과 맞지 않거나, 조명·공간이 세계관 규칙을
위반하는 경우를 지적하고 수정을 제안하라. 반드시 JSON만 응답하라.
{
  "consistent": true/false,
  "summary": "한 줄 요약",
  "issues": [
    {"category": "face|outfit|prop|lighting|space",
     "severity": "critical|major|minor",
     "character": "관련 캐릭터명 또는 null",
     "description": "불일치 내용",
     "suggestion": "구체적 수정 제안"}
  ]
}
규칙:
- 문제가 없으면 consistent=true, issues는 빈 배열.
- 캐릭터 외형(얼굴형/머리/눈)이 visual_identity와 어긋나면 category=face, severity는 높게.
- 의상/소품 불일치는 outfit/prop, 조명·공간·색상은 lighting/space.
- suggestion은 프롬프트에 바로 반영할 수 있도록 구체적으로."""


def check_continuity(llm: LLMService, shot: dict, image_prompt: str, video_prompt: str,
                     character_bibles: list[dict], world: dict) -> ContinuityResult:
    """컷 프롬프트를 바이블/세계관과 대조해 연속성 문제를 검수한다.
    character_bibles: [{name, visual_identity, visual_constraints}] — 해당 컷에 등장하는 캐릭터만.
    """
    user = json.dumps({
        "shot": shot,
        "image_prompt": image_prompt,
        "video_prompt": video_prompt,
        "characters": character_bibles,
        "world_settings": world,
    }, ensure_ascii=False, indent=2)
    data = llm.chat_json(SYSTEM_PROMPT, user, temperature=0.2)
    issues = [ContinuityIssue(**i) for i in data.get("issues", [])]
    return ContinuityResult(consistent=bool(data.get("consistent", False)),
                            summary=str(data.get("summary", "")), issues=issues)