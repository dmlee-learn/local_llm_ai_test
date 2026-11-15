"""바이블 에이전트 (agents.md 3번): 캐릭터 바이블/세계관 생성 및 버전 관리."""
from __future__ import annotations

from ..models.db_models import Character, WorldSetting, next_version
from ..services.llm_service import LLMService

SYSTEM_PROMPT = """너는 AI 드라마의 캐릭터 바이블 작성 전문가다.
주어진 분석 결과를 바탕으로 각 캐릭터의 생성용 바이블을 작성하라. JSON만 응답하라.
{
  "characters": [
    {
      "name": "...",
      "visual_identity": "이미지 생성에 직접 사용되는 영문 외형 프롬프트 (의상/체형/표정/연령 포함, 300자 이내)",
      "voice_tone": "대사 톤 설명",
      "key_scenes": ["등장하는 주요 장면 요약"]
    }
  ],
  "world_setting_summary": "영상 생성에 직접 사용되는 영문 세계관 프롬프트 (시대/장소/분위기, 200자 이내)"
}
- visual_identity는 모든 컷에서 동일한 인물로 생성되도록 구체적이고 일관된 묘사여야 한다.
- 원문에 없는 세부 사항(예: 정확한 눈 색)은 추론해 채워도 되지만 과장하지 마라."""


def build_bible(llm: LLMService, db, project_id: int,
                analysis: dict) -> tuple[list[Character], WorldSetting]:
    """분석 결과를 DB에 버전 관리된 캐릭터/세계관 레코드로 저장."""
    data = llm.chat_json(SYSTEM_PROMPT, _fmt(analysis), temperature=0.3)

    world_content = {
        **_world_from_analysis(analysis.get("world_settings", {})),
        "visual_summary": {"value": data.get("world_setting_summary", ""), "provenance": "GENERATED"},
    }
    world = WorldSetting(project_id=project_id,
                         version=next_version(db, WorldSetting, project_id),
                         content=world_content, status="DRAFT")
    db.add(world)

    chars: list[Character] = []
    for i, c in enumerate(data.get("characters", []), start=1):
        code = f"CHAR_{i:03d}"
        content = {
            "role": {"value": _find_role(analysis, c.get("name", "")), "provenance": "INFERRED"},
            "appearance": _appearance_from_analysis(analysis, c.get("name", "")),
            "visual_identity": {"value": c.get("visual_identity", ""), "provenance": "GENERATED"},
            "voice_tone": {"value": c.get("voice_tone", ""), "provenance": "GENERATED"},
            "key_scenes": {"value": c.get("key_scenes", []), "provenance": "INFERRED"},
        }
        ch = Character(project_id=project_id, character_code=code,
                       name=c.get("name", f"캐릭터{i}"),
                       version=next_version(db, Character, project_id, Character.character_code == code),
                       content=content, status="DRAFT")
        db.add(ch)
        chars.append(ch)
    return chars, world


def _fmt(analysis: dict) -> str:
    import json as _json
    return _json.dumps(analysis, ensure_ascii=False, indent=2)


def _world_from_analysis(ws: dict) -> dict:
    out = {}
    for key in ("era", "location", "atmosphere", "rules"):
        v = ws.get(key)
        if isinstance(v, dict):
            out[key] = v
        elif v is not None:
            out[key] = {"value": v, "provenance": "INFERRED"}
    return out


def _find_role(analysis: dict, name: str) -> str:
    for c in analysis.get("characters", []):
        if c.get("name") == name:
            return c.get("role", "조연")
    return "조연"


def _appearance_from_analysis(analysis: dict, name: str) -> dict:
    for c in analysis.get("characters", []):
        if c.get("name") == name and isinstance(c.get("appearance"), dict):
            return c["appearance"]
    return {"value": "", "provenance": "INFERRED"}
