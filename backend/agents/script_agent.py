"""시나리오 에이전트 (agents.md 4번): 에피소드 -> 장면 -> 컷 분해."""
from __future__ import annotations

from ..services.llm_service import LLMService

SYSTEM_PROMPT = """너는 AI 드라마 시나리오 작가다.
주어진 줄거리(에피소드)를 영상 촬영 단위로 분해하라. JSON만 응답하라.
{
  "episodes": [
    {
      "title": "...",
      "summary": "...",
      "scenes": [
        {
          "title": "...",
          "location": "장소(세계관과 일치)",
          "time_of_day": "day|night|dawn|dusk",
          "summary": "장면 요약",
          "shots": [
            {
              "camera": {"shot_size": "ECU|CU|MC|MS|WS|ELS", "angle": "eye_level|low|high|aerial|over_shoulder", "movement": "static|pan|tilt|dolly|handheld"},
              "action": "연기/감정 지시",
              "dialogue": "대사(없으면 null)",
              "characters": ["캐릭터 이름"]
            }
          ]
        }
      ]
    }
  ]
}
규칙:
- 1개 장면은 3~8개의 컷으로 구성한다.
- camera 값은 위 열거형 중 하나만 사용한다.
- characters는 주어진 캐릭터 목록의 이름과 정확히 일치해야 한다."""


def break_down_script(llm: LLMService, synopsis: str,
                      character_names: list[str]) -> list:
    """줄거리를 episodes[] 구조로 분해. 캐릭터 이름 목록을 함께 전달해 일관성 유지."""
    user = (f"등장 캐릭터: {', '.join(character_names)}\n\n"
            f"에피소드 줄거리:\n{synopsis}")
    data = llm.chat_json(SYSTEM_PROMPT, user, temperature=0.4)
    if isinstance(data, dict):
        return data.get("episodes", [])
    if isinstance(data, list):
        return data
    return []


def map_character_codes(episodes: list[dict], name_to_code: dict[str, str]) -> None:
    """shots[].characters(이름)를 character_code로 치환 (in-place)."""
    for ep in episodes:
        for scene in ep.get("scenes", []):
            for shot in scene.get("shots", []):
                codes = [name_to_code.get(n, n) for n in shot.pop("characters", [])]
                shot["character_codes"] = codes
