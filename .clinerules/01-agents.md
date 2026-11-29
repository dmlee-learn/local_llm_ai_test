# AI 드라마 제작 에이전트 — 작업 가이드 (AGENTS.md)

이 저장소는 **소설·줄거리를 영상 제작 설계서로 변환하는 웹 기반 AI 드라마 제작 에이전트**를 개발하기 위한 워크스페이스입니다.
상세 설계는 `설계안/AI 드라마 제작 에이전트 설계안 4173c356cca6805fb3f2c38b5e821be7.md` 를 참고하세요.

## 1. 프로젝트 목표

- 소설 파일(TXT, Markdown, DOCX, PDF) 또는 간단한 줄거리를 입력받으면 AI가 작품을 분석하고
  캐릭터 바이블·세계관·에피소드/장면/컷 분할·이미지/영상 생성 프롬프트까지 만들어 준다.
- ComfyUI(OpenAI 호환 LLM 서버 + HTTP API)와 연결해 실제 이미지·영상 생성까지 이어진다.
- 하드웨어에 종속되지 않도록, LLM과 생성 엔진은 모두 **API로만** 접근한다.

## 2. 핵심 설계 원칙 (반드시 준수)

1. **작품 설정을 데이터로 관리한다.**
   - 매번 LLM이 소설을 다시 해석해 캐릭터 외형을 바꾸지 않는다.
   - 모든 설정(캐릭터, 세계관, 장소)은 JSON 스키마로 검증된 뒤 DB에 저장하고 버전 관리한다.
2. **제작 단계마다 승인받는다.**
   - `생성 → 검토 → 승인 → 다음 단계` 흐름. 사용자가 승인하지 않은 설정·이미지는 다음 단계로 넘기지 않는다.
3. **LLM 판단과 실제 생성을 분리한다.**
   - LLM은 제작 계획(설정, 콘티, 프롬프트)만 만든다.
   - 이미지/영상 생성은 ComfyUI가 정해진 워크플로 JSON을 실행해 수행한다.

## 3. 시스템 아키텍처

| 계층 | 기술 | 역할 |
|---|---|---|
| Web Frontend | React + Next.js | 작품 관리 · 설정 편집 · 승인 · 결과물 미리보기 |
| Backend / Orchestrator | Python + FastAPI | 에이전트 실행, API, 작업 큐, 승인 관리 |
| Database | PostgreSQL (프로토타입은 SQLite) | 작품·설정·자재·작업 이력 |
| LLM Server | OpenAI 호환 API | 소설 분석, 설정 생성, 장면 분할, 프롬프트 작성 |
| ComfyUI Server | HTTP API (`POST /prompt`, `GET /history/{id}`, WebSocket) | 이미지/영상 생성 워크플로 실행 |
| Storage | 로컬 스토리지 | 원작 파일 · 이미지 · 영상 · 프롬프트 · 제작 이력 |

- LLM 호출은 반드시 `backend/services/llm_service.py` 를 통해서만 수행한다 (프론트엔드가 모델에 종속되지 않도록).
- ComfyUI·LLM 서버는 인터넷에 직접 노출하지 않고 백엔드에서만 접근하게 한다.
- 작업 실행 시 기록할 필수 정보: 사용 모델/버전, 프롬프트 원문 및 버전, 입력 참조 이미지, 시드/생성 설정, 워크플로 버전, 결과/오류 로그, 승인자·승인 시점.

## 4. 에이전트 역할 구성

초기에는 **단일 오케스트레이터(Master Agent)가 전문 작업 모듈을 호출**하는 구조를 사용한다.
모듈 간 데이터는 정해진 JSON 스키마로만 전달한다.

| 모듈 | 책임 | 주요 출력 |
|---|---|---|
| Master Agent | 작업 총괄, 순서·승인 상태·데이터 전달 관리 | 작업 플로우 제어 |
| ① Story Agent | 소설 분석, 줄거리 요약, 인물 관계, 사건 구조, 에피소드 분리 | 작품 설정 JSON |
| ② Character Agent | 캐릭터 바이블: 외형, 의상, 성격, 표정, 기준 이미지 설정 | `character` 스키마 (appearance, personality, default_outfit, visual_constraints) |
| ③ World Agent | 세계관, 장소, 시대, 건축, 소품, 조명·색상 규칙 | `world_settings` 스키마 |
| ④ Director Agent | 시나리오 변환, 장면 분할, 컷별 카메라 구도, 연기/감정 지시, 콘티 | `scene` / `shot` 스키마 |
| ⑤ Production Agent | Flux/Wan 프롬프트 작성, ComfyUI 워크플로 실행, 결과 검수 | `prompt`, `job`, `asset` 기록 |

캐릭터 출력 예시 스키마:

```json
{
  "character_id": "CHAR_001",
  "name": "서윤",
  "appearance": { "age": 27, "hair": "긴 검은 머리", "eyes": "짙은 갈색", "face_shape": "갸름한 얼굴" },
  "personality": { "traits": ["내성적", "신중함"], "speech_style": "짧고 절제된 표현" },
  "default_outfit": { "description": "검은색 롱코트" },
  "visual_constraints": ["얼굴형 유지", "헤어스타일 유지", "은색 목걸이 유지"]
}
```

## 5. 승인 기반 파이프라인

- 상태: `DRAFT → GENERATING → REVIEW → APPROVED | REJECTED | REVISION`, 실패 시 `FAILED`
- **승인 = 해당 설정 버전 확정.** 수정 시 기존 설정을 덮어쓰지 않고 새 버전(v1, v2, …)을 생성한다.
- 이미 생성된 결과물은 어떤 설정 버전으로 만들어졌는지 추적 가능해야 한다.
- 승인 여부와 생성 작업 상태는 별도로 관리한다 (이미지 생성 완료 ≠ 승인).

### 설정 출처(Provenance) 구분 — 반드시 유지

| 구분 | 의미 |
|---|---|
| `SOURCE` | 원작에 명시된 사실 |
| `INFERRED` | AI가 원작에서 추론한 내용 |
| `GENERATED` | AI가 새로 창작한 설정 |
| `USER_APPROVED` | 사용자가 최종 확정한 설정 |

AI 생성 설정을 원작의 공식 설정으로 착각하지 않도록 모든 설정 항목에 출처를 붙인다.

## 6. 데이터 모델 (핵심 테이블)

`projects`, `source_documents`, `world_settings`(버전), `characters`, `character_versions`,
`locations`, `episodes`, `scenes`, `shots`, `assets`, `prompts`, `workflows`, `jobs`, `approvals`

- 1개 장면(Scene)은 여러 컷(Shot)으로 구성된다. 각 컷에 이미지/영상 프롬프트, 카메라 설정,
  참조 캐릭터, 생성 결과를 연결한다.
- 파일 업로드는 확장자와 실제 파일 형식을 검증하고, 프로젝트별 저장 경로를 격리한다.

## 7. 백엔드 API (초안)

| Method | API | 기능 |
|---|---|---|
| POST | `/api/projects` | 작품 생성 |
| POST | `/api/projects/{id}/documents` | 원작 업로드 |
| POST | `/api/projects/{id}/analyze` | 작품 분석 |
| GET | `/api/projects/{id}/settings` | 작품 설정 조회 |
| POST | `/api/characters` | 캐릭터 생성 |
| POST | `/api/episodes` / `scenes` / `shots` | 에피소드·장면·컷 생성 |
| POST | `/api/jobs` · GET `/api/jobs/{id}` | 생성 작업 등록·상태 조회 |
| POST | `/api/approvals` | 승인 또는 반려 |
| POST | `/api/comfyui/execute` | ComfyUI 실행 |

## 8. 프로젝트 구조

```
ai-drama-agent/
├── frontend/            # Next.js: projects, characters, episodes, production 화면
│   ├── app/
│   └── components/
├── backend/
│   ├── api/             # FastAPI 라우터
│   ├── agents/          # story_agent.py, character_agent.py, world_agent.py,
│   │                    # director_agent.py, production_agent.py
│   ├── services/        # llm_service.py, comfyui_service.py, document_service.py, asset_service.py
│   ├── schemas/         # JSON 스키마 검증
│   ├── models/          # DB 모델
│   ├── workflows/       # ComfyUI 워크플로 JSON (character_master, flux_background, wan_i2v …)
│   └── main.py
├── storage/projects/    # 원작·이미지·영상 저장
└── docker-compose.yml
```

## 9. 웹 화면 (6개)

1. 프로젝트 대시보드 — 작품 목록, 진행 상태, 승인 대기 항목
2. 원작 관리 — 업로드, 줄거리 입력, 챕터 관리, 분석 결과
3. 캐릭터·세계관 관리 — 바이블, 외형 이미지, 의상, 장소, 버전 관리
4. 에피소드·콘티 — 장면/컷 순서, 카메라 구도, 연기 지시
5. 이미지·영상 제작 — 프롬프트 편집, ComfyUI 실행, 결과 비교, 재생성
6. 검수·승인 — 승인/반려, 버전 비교, 제작 이력

## 10. 사용 가능한 스킬 (skills/ 폴더)

이 저장소의 `skills/` 폴더에 아래 스킬을 복사해 두었다. 해당 작업 시 SKILL.md를 먼저 읽고 따르라.

| 스킬 | 사용 시점 |
|---|---|
| `skills/frontend-design` | Next.js 관리 화면·승인 화면 등 UI를 만들거나 개선할 때 |
| `skills/webapp-testing` | 웹 애플리케이션을 브라우저로 테스트할 때 (Playwright) |
| `skills/docx` | 원작 DOCX 파일을 읽거나, 설정서/콘티 문서를 DOCX로 내보낼 때 |
| `skills/pdf` | 원작 PDF 파일을 읽거나, 결과물을 PDF로 내보낼 때 |
| `skills/claude-api` | LLM 호출 코드(`llm_service`)를 작성·수정할 때 API 사용법 참고 |
| `skills/skill-creator` | 드라마 파이프라인 전용 스킬(예: story-analysis, character-bible, shot-prompt)을 새로 만들거나 개선할 때 |

## 11. 개발 우선순위 (MVP 체크리스트)

Phase 1 — 소설을 영상 제작 설계서로 변환하는 에이전트:
- [ ] 웹에서 작품 프로젝트 생성
- [ ] 소설 파일 업로드 및 간단한 줄거리 입력
- [ ] LLM(OpenAI 호환 API) 연결
- [ ] 소설 분석 및 작품 설정 JSON 생성
- [ ] 캐릭터 바이블 및 세계관 생성 (버전 관리 포함)
- [ ] 에피소드·장면·컷 분할
- [ ] Flux/Wan 프롬프트 자동 생성
- [ ] 단계별 승인 및 수정 이력 관리

Phase 2 — 실제 생성 연동:
- [ ] ComfyUI 이미지 생성 연결 (캐릭터 기준 이미지 → 장면 키프레임)
- [ ] ComfyUI 영상 생성 연결 (승인된 이미지 기반 I2V)
- [ ] 연속성 검수 (얼굴·의상·소품·공간·조명 비교, 수정 대상 자동 제안)

> 첫 번째 개발 단위: 소설 파일 또는 줄거리를 입력하면 작품 분석 결과가 생성되고,
> 사용자가 승인하면 캐릭터 바이블과 세계관 설정이 만들어지는 웹 애플리케이션.

## 12. 작업 규칙

- 작업을 시작하기 전에 반드시 `doc/memory.md`(교훈 & 문제 기록)를 읽고, 작업 중 문제가 발생하면 그곳에 기록한다. 일반화 가능한 교훈은 "지침"으로 승격해 같은 실수를 반복하지 않는다.
- 새로운 코드는 위 프로젝트 구조와 기존 컨벤션에 맞춰 작성한다.
- LLM 출력은 항상 스키마 검증 후 저장한다. 필드 누락·형식 오류는 승인 요청 전에 재생성하거나 오류로 표시한다.
- 생성 작업(ComfyUI)은 비동기 Job으로 처리하고, 실패 시 입력값과 오류 로그를 보존해 재실행 가능하게 한다.
- API 키 등 비밀정보는 환경변수로 관리하며 코드에 하드코딩하지 않는다.

---

<!-- AGENT-FOUNDATION-START -->
# AI 드라마 제작 에이전트 — 작업 가이드 (AGENTS.md)

이 저장소는 **소설·줄거리를 영상 제작 설계서로 변환하는 웹 기반 AI 드라마 제작 에이전트**를 개발하기 위한 워크스페이스입니다.
상세 설계는 `설계안/AI 드라마 제작 에이전트 설계안 4173c356cca6805fb3f2c38b5e821be7.md` 를 참고하세요.

## 1. 프로젝트 목표

- 소설 파일(TXT, Markdown, DOCX, PDF) 또는 간단한 줄거리를 입력받으면 AI가 작품을 분석하고
  캐릭터 바이블·세계관·에피소드/장면/컷 분할·이미지/영상 생성 프롬프트까지 만들어 준다.
- ComfyUI(OpenAI 호환 LLM 서버 + HTTP API)와 연결해 실제 이미지·영상 생성까지 이어진다.
- 하드웨어에 종속되지 않도록, LLM과 생성 엔진은 모두 **API로만** 접근한다.

## 2. 핵심 설계 원칙 (반드시 준수)

1. **작품 설정을 데이터로 관리한다.**
   - 매번 LLM이 소설을 다시 해석해 캐릭터 외형을 바꾸지 않는다.
   - 모든 설정(캐릭터, 세계관, 장소)은 JSON 스키마로 검증된 뒤 DB에 저장하고 버전 관리한다.
2. **제작 단계마다 승인받는다.**
   - `생성 → 검토 → 승인 → 다음 단계` 흐름. 사용자가 승인하지 않은 설정·이미지는 다음 단계로 넘기지 않는다.
3. **LLM 판단과 실제 생성을 분리한다.**
   - LLM은 제작 계획(설정, 콘티, 프롬프트)만 만든다.
   - 이미지/영상 생성은 ComfyUI가 정해진 워크플로 JSON을 실행해 수행한다.

## 3. 시스템 아키텍처

| 계층 | 기술 | 역할 |
|---|---|---|
| Web Frontend | React + Next.js | 작품 관리 · 설정 편집 · 승인 · 결과물 미리보기 |
| Backend / Orchestrator | Python + FastAPI | 에이전트 실행, API, 작업 큐, 승인 관리 |
| Database | PostgreSQL (프로토타입은 SQLite) | 작품·설정·자재·작업 이력 |
| LLM Server | OpenAI 호환 API | 소설 분석, 설정 생성, 장면 분할, 프롬프트 작성 |
| ComfyUI Server | HTTP API (`POST /prompt`, `GET /history/{id}`, WebSocket) | 이미지/영상 생성 워크플로 실행 |
| Storage | 로컬 스토리지 | 원작 파일 · 이미지 · 영상 · 프롬프트 · 제작 이력 |

- LLM 호출은 반드시 `backend/services/llm_service.py` 를 통해서만 수행한다 (프론트엔드가 모델에 종속되지 않도록).
- ComfyUI·LLM 서버는 인터넷에 직접 노출하지 않고 백엔드에서만 접근하게 한다.
- 작업 실행 시 기록할 필수 정보: 사용 모델/버전, 프롬프트 원문 및 버전, 입력 참조 이미지, 시드/생성 설정, 워크플로 버전, 결과/오류 로그, 승인자·승인 시점.

## 4. 에이전트 역할 구성

초기에는 **단일 오케스트레이터(Master Agent)가 전문 작업 모듈을 호출**하는 구조를 사용한다.
모듈 간 데이터는 정해진 JSON 스키마로만 전달한다.

| 모듈 | 책임 | 주요 출력 |
|---|---|---|
| Master Agent | 작업 총괄, 순서·승인 상태·데이터 전달 관리 | 작업 플로우 제어 |
| ① Story Agent | 소설 분석, 줄거리 요약, 인물 관계, 사건 구조, 에피소드 분리 | 작품 설정 JSON |
| ② Character Agent | 캐릭터 바이블: 외형, 의상, 성격, 표정, 기준 이미지 설정 | `character` 스키마 (appearance, personality, default_outfit, visual_constraints) |
| ③ World Agent | 세계관, 장소, 시대, 건축, 소품, 조명·색상 규칙 | `world_settings` 스키마 |
| ④ Director Agent | 시나리오 변환, 장면 분할, 컷별 카메라 구도, 연기/감정 지시, 콘티 | `scene` / `shot` 스키마 |
| ⑤ Production Agent | Flux/Wan 프롬프트 작성, ComfyUI 워크플로 실행, 결과 검수 | `prompt`, `job`, `asset` 기록 |

캐릭터 출력 예시 스키마:

```json
{
  "character_id": "CHAR_001",
  "name": "서윤",
  "appearance": { "age": 27, "hair": "긴 검은 머리", "eyes": "짙은 갈색", "face_shape": "갸름한 얼굴" },
  "personality": { "traits": ["내성적", "신중함"], "speech_style": "짧고 절제된 표현" },
  "default_outfit": { "description": "검은색 롱코트" },
  "visual_constraints": ["얼굴형 유지", "헤어스타일 유지", "은색 목걸이 유지"]
}
```

## 5. 승인 기반 파이프라인

- 상태: `DRAFT → GENERATING → REVIEW → APPROVED | REJECTED | REVISION`, 실패 시 `FAILED`
- **승인 = 해당 설정 버전 확정.** 수정 시 기존 설정을 덮어쓰지 않고 새 버전(v1, v2, …)을 생성한다.
- 이미 생성된 결과물은 어떤 설정 버전으로 만들어졌는지 추적 가능해야 한다.
- 승인 여부와 생성 작업 상태는 별도로 관리한다 (이미지 생성 완료 ≠ 승인).

### 설정 출처(Provenance) 구분 — 반드시 유지

| 구분 | 의미 |
|---|---|
| `SOURCE` | 원작에 명시된 사실 |
| `INFERRED` | AI가 원작에서 추론한 내용 |
| `GENERATED` | AI가 새로 창작한 설정 |
| `USER_APPROVED` | 사용자가 최종 확정한 설정 |

AI 생성 설정을 원작의 공식 설정으로 착각하지 않도록 모든 설정 항목에 출처를 붙인다.

## 6. 데이터 모델 (핵심 테이블)

`projects`, `source_documents`, `world_settings`(버전), `characters`, `character_versions`,
`locations`, `episodes`, `scenes`, `shots`, `assets`, `prompts`, `workflows`, `jobs`, `approvals`

- 1개 장면(Scene)은 여러 컷(Shot)으로 구성된다. 각 컷에 이미지/영상 프롬프트, 카메라 설정,
  참조 캐릭터, 생성 결과를 연결한다.
- 파일 업로드는 확장자와 실제 파일 형식을 검증하고, 프로젝트별 저장 경로를 격리한다.

## 7. 백엔드 API (초안)

| Method | API | 기능 |
|---|---|---|
| POST | `/api/projects` | 작품 생성 |
| POST | `/api/projects/{id}/documents` | 원작 업로드 |
| POST | `/api/projects/{id}/analyze` | 작품 분석 |
| GET | `/api/projects/{id}/settings` | 작품 설정 조회 |
| POST | `/api/characters` | 캐릭터 생성 |
| POST | `/api/episodes` / `scenes` / `shots` | 에피소드·장면·컷 생성 |
| POST | `/api/jobs` · GET `/api/jobs/{id}` | 생성 작업 등록·상태 조회 |
| POST | `/api/approvals` | 승인 또는 반려 |
| POST | `/api/comfyui/execute` | ComfyUI 실행 |

## 8. 프로젝트 구조

```
ai-drama-agent/
├── frontend/            # Next.js: projects, characters, episodes, production 화면
│   ├── app/
│   └── components/
├── backend/
│   ├── api/             # FastAPI 라우터
│   ├── agents/          # story_agent.py, character_agent.py, world_agent.py,
│   │                    # director_agent.py, production_agent.py
│   ├── services/        # llm_service.py, comfyui_service.py, document_service.py, asset_service.py
│   ├── schemas/         # JSON 스키마 검증
│   ├── models/          # DB 모델
│   ├── workflows/       # ComfyUI 워크플로 JSON (character_master, flux_background, wan_i2v …)
│   └── main.py
├── storage/projects/    # 원작·이미지·영상 저장
└── docker-compose.yml
```

## 9. 웹 화면 (6개)

1. 프로젝트 대시보드 — 작품 목록, 진행 상태, 승인 대기 항목
2. 원작 관리 — 업로드, 줄거리 입력, 챕터 관리, 분석 결과
3. 캐릭터·세계관 관리 — 바이블, 외형 이미지, 의상, 장소, 버전 관리
4. 에피소드·콘티 — 장면/컷 순서, 카메라 구도, 연기 지시
5. 이미지·영상 제작 — 프롬프트 편집, ComfyUI 실행, 결과 비교, 재생성
6. 검수·승인 — 승인/반려, 버전 비교, 제작 이력

## 10. 사용 가능한 스킬 (skills/ 폴더)

이 저장소의 `skills/` 폴더에 아래 스킬을 복사해 두었다. 해당 작업 시 SKILL.md를 먼저 읽고 따르라.

| 스킬 | 사용 시점 |
|---|---|
| `skills/frontend-design` | Next.js 관리 화면·승인 화면 등 UI를 만들거나 개선할 때 |
| `skills/webapp-testing` | 웹 애플리케이션을 브라우저로 테스트할 때 (Playwright) |
| `skills/docx` | 원작 DOCX 파일을 읽거나, 설정서/콘티 문서를 DOCX로 내보낼 때 |
| `skills/pdf` | 원작 PDF 파일을 읽거나, 결과물을 PDF로 내보낼 때 |
| `skills/claude-api` | LLM 호출 코드(`llm_service`)를 작성·수정할 때 API 사용법 참고 |
| `skills/skill-creator` | 드라마 파이프라인 전용 스킬(예: story-analysis, character-bible, shot-prompt)을 새로 만들거나 개선할 때 |

## 11. 개발 우선순위 (MVP 체크리스트)

Phase 1 — 소설을 영상 제작 설계서로 변환하는 에이전트:
- [ ] 웹에서 작품 프로젝트 생성
- [ ] 소설 파일 업로드 및 간단한 줄거리 입력
- [ ] LLM(OpenAI 호환 API) 연결
- [ ] 소설 분석 및 작품 설정 JSON 생성
- [ ] 캐릭터 바이블 및 세계관 생성 (버전 관리 포함)
- [ ] 에피소드·장면·컷 분할
- [ ] Flux/Wan 프롬프트 자동 생성
- [ ] 단계별 승인 및 수정 이력 관리

Phase 2 — 실제 생성 연동:
- [ ] ComfyUI 이미지 생성 연결 (캐릭터 기준 이미지 → 장면 키프레임)
- [ ] ComfyUI 영상 생성 연결 (승인된 이미지 기반 I2V)
- [ ] 연속성 검수 (얼굴·의상·소품·공간·조명 비교, 수정 대상 자동 제안)

> 첫 번째 개발 단위: 소설 파일 또는 줄거리를 입력하면 작품 분석 결과가 생성되고,
> 사용자가 승인하면 캐릭터 바이블과 세계관 설정이 만들어지는 웹 애플리케이션.

## 12. 작업 규칙

- 작업을 시작하기 전에 반드시 `doc/memory.md`(교훈 & 문제 기록)를 읽고, 작업 중 문제가 발생하면 그곳에 기록한다. 일반화 가능한 교훈은 "지침"으로 승격해 같은 실수를 반복하지 않는다.
- 새로운 코드는 위 프로젝트 구조와 기존 컨벤션에 맞춰 작성한다.
- LLM 출력은 항상 스키마 검증 후 저장한다. 필드 누락·형식 오류는 승인 요청 전에 재생성하거나 오류로 표시한다.
- 생성 작업(ComfyUI)은 비동기 Job으로 처리하고, 실패 시 입력값과 오류 로그를 보존해 재실행 가능하게 한다.
- API 키 등 비밀정보는 환경변수로 관리하며 코드에 하드코딩하지 않는다.

---


# AI 에이전트 엔지니어링 표준 규칙 (Engineering Foundations)

## 1. 작업 전 핵심 원칙 (Core Principles)
- **기반 우선 (Subtract Before You Add):** 새 코드를 작성하기 전에 불필요한 죽은 코드와 중복 검증 로직부터 제거한다.
- **규칙의 코드화 (Encode Lessons in Structure):** 동일한 실수를 교정받았다면 이 문서에 줄을 추가하는 대신 린트 규칙, 타입 제약, 테스트 케이스로 먼저 구현한다.
- **주석 99% 금지:** 코드를 설명하거나 임시방편을 정당화하는 주석은 금지한다. 명확한 함수명과 타입으로 의도를 표현한다.
- **자율 진행 (Never Block on Human):** 되돌릴 수 없는 파괴적 작업(DB 삭제, 강제 푸시 등)이 아니면 질문으로 멈추지 말고 끝까지 구현·검증한 뒤 보고한다.

## 2. 아키텍처 및 코드 규율
- **경계 규율 (Boundary Discipline):** 외부 입력은 시스템 경계에서 파싱 및 검증하고, 핵심 도메인 로직은 부수 효과가 없는 순수 함수로 유지한다.
- **땜질 금지:** 에러 무시, 임의의 지연(sleep), 정적 분석 우회 주석으로 문제를 덮지 말고 근본 원인을 수정한다.
- **아키텍처 격리:** 코어/도메인 레이어는 UI나 인프라 레이어를 절대 역참조(import)할 수 없다.

## 3. 완료 기준 및 검증 의무 (Prove It Works)
- "작성했습니다" 또는 "컴파일됩니다"로 작업을 끝내지 않는다.
- 모든 작업 완료 전 반드시 `powershell -ExecutionPolicy Bypass -File .\scripts\check.ps1` (또는 `.\scripts\check.bat`)를 실행해 정적 분석·타입·아키텍처·테스트가 모두 통과함을 증명한다.
- 기능 탐색 시 추측하지 말고 `.agents/skills/verify/feature-map.md`에 정의된 공식 명칭과 검증 절차를 따른다.
- PR 또는 최종 보고 시 다음 **실행 증거(Artifacts)**를 함께 제시한다:
  1. 검증 스크립트 통과 결과 요약
  2. 실제 실행을 통해 확인한 테스트 로그, CLI/API 출력, 또는 상태 변화 요약
<!-- AGENT-FOUNDATION-END -->
