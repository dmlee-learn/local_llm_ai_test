# AI 드라마 제작 에이전트 (AI Drama Agent)

**소설·줄거리를 영상 제작 설계서로 변환하는 웹 기반 AI 드라마 제작 에이전트**입니다.

- 소설 파일(TXT, Markdown, DOCX, PDF) 또는 간단한 줄거리를 입력하면 AI가 작품을 분석하고
  **캐릭터 바이블 · 세계관 · 에피소드/장면/컷 분할 · 이미지/영상 생성 프롬프트**까지 만들어 줍니다.
- ComfyUI(OpenAI 호환 LLM 서버 + HTTP API)와 연결해 실제 이미지·영상 생성까지 이어집니다.
- 하드웨어에 종속되지 않도록, LLM과 생성 엔진은 모두 **API로만** 접근합니다.

> 상세 설계: [`설계안/AI 드라마 제작 에이전트 설계안 4173c356cca6805fb3f2c38b5e821be7.md`](설계안/AI%20드라마%20제작%20에이전트%20설계안%204173c356cca6805fb3f2c38b5e821be7.md)
> 작업 지침: [`agents.md`](agents.md)

## 핵심 설계 원칙

1. **작품 설정을 데이터로 관리한다.**
   매번 LLM이 소설을 다시 해석해 캐릭터 외형을 바꾸지 않도록, 모든 설정(캐릭터·세계관·장소)은
   JSON 스키마로 검증된 뒤 DB에 저장하고 버전(v1, v2, …)으로 관리합니다.
2. **제작 단계마다 승인받는다.**
   `생성 → 검토 → 승인 → 다음 단계` 흐름을 따릅니다. 사용자가 승인하지 않은 설정·이미지는
   다음 단계로 넘기지 않습니다.
3. **LLM 판단과 실제 생성을 분리한다.**
   LLM은 제작 계획(설정, 콘티, 프롬프트)만 만들고, 이미지/영상 생성은 ComfyUI가
   정해진 워크플로 JSON을 실행해 수행합니다.

## 시스템 아키텍처

| 계층 | 기술 | 역할 |
|---|---|---|
| Web Frontend | React + Next.js | 작품 관리 · 설정 편집 · 승인 · 결과물 미리보기 |
| Backend / Orchestrator | Python + FastAPI | 에이전트 실행, API, 작업 큐, 승인 관리 |
| Database | PostgreSQL (프로토타입: SQLite) | 작품·설정·자재·작업 이력 |
| LLM Server | OpenAI 호환 API | 소설 분석, 설정 생성, 장면 분할, 프롬프트 작성 |
| ComfyUI Server | HTTP API (`POST /prompt`, `GET /history/{id}`, WebSocket) | 이미지/영상 생성 워크플로 실행 |
| Storage | 로컬 스토리지 | 원작 파일 · 이미지 · 영상 · 프롬프트 · 제작 이력 |

- LLM 호출은 반드시 `backend/services/llm_service.py`를 통해서만 수행합니다.
- ComfyUI·LLM 서버는 인터넷에 직접 노출하지 않고 백엔드에서만 접근하게 합니다.
- 작업 실행 시 필수 기록: 사용 모델/버전, 프롬프트 원문 및 버전, 입력 참조 이미지,
  시드/생성 설정, 워크플로 버전, 결과/오류 로그, 승인자·승인 시점.

## 에이전트 역할 구성

초기에는 **단일 오케스트레이터(Master Agent)가 전문 작업 모듈을 호출**하는 구조를 사용합니다.
모듈 간 데이터는 정해진 JSON 스키마로만 전달합니다.

| 모듈 | 책임 | 주요 출력 |
|---|---|---|
| Master Agent | 작업 총괄, 순서·승인 상태·데이터 전달 관리 | 작업 플로우 제어 |
| ① Story Agent | 소설 분석, 줄거리 요약, 인물 관계, 사건 구조, 에피소드 분리 | 작품 설정 JSON |
| ② Character Agent | 캐릭터 바이블: 외형, 의상, 성격, 표정, 기준 이미지 설정 | `character` 스키마 (appearance, personality, default_outfit, visual_constraints) |
| ③ World Agent | 세계관, 장소, 시대, 건축, 소품, 조명·색상 규칙 | `world_settings` 스키마 |
| ④ Director Agent | 시나리오 변환, 장면 분할, 컷별 카메라 구도, 연기/감정 지시, 콘티 | `scene` / `shot` 스키마 |
| ⑤ Production Agent | Flux/Wan 프롬프트 작성, ComfyUI 워크플로 실행, 결과 검수 | `prompt`, `job`, `asset` 기록 |

## 승인 기반 파이프라인

- 상태: `DRAFT → GENERATING → REVIEW → APPROVED | REJECTED | REVISION`, 실패 시 `FAILED`
- **승인 = 해당 설정 버전 확정.** 수정 시 기존 설정을 덮어쓰지 않고 새 버전(v1, v2, …)을 생성합니다.
- 이미 생성된 결과물은 어떤 설정 버전으로 만들어졌는지 추적 가능해야 합니다.
- 승인 여부와 생성 작업 상태는 별도로 관리합니다 (이미지 생성 완료 ≠ 승인).

### 설정 출처(Provenance) 구분 — 반드시 유지

| 구분 | 의미 |
|---|---|
| `SOURCE` | 원작에 명시된 사실 |
| `INFERRED` | AI가 원작에서 추론한 내용 |
| `GENERATED` | AI가 새로 창작한 설정 |
| `USER_APPROVED` | 사용자가 최종 확정한 설정 |

AI 생성 설정을 원작의 공식 설정으로 착각하지 않도록 모든 설정 항목에 출처를 붙입니다.

## 데이터 모델 (핵심 테이블)

`projects`, `source_documents`, `world_settings`(버전), `characters`, `character_versions`,
`locations`, `episodes`, `scenes`, `shots`, `assets`, `prompts`, `workflows`, `jobs`, `approvals`

- 1개 장면(Scene)은 여러 컷(Shot)으로 구성됩니다. 각 컷에 이미지/영상 프롬프트, 카메라 설정,
  참조 캐릭터, 생성 결과를 연결합니다.

## 백엔드 API (초안)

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

> 실제 구현된 API는 `doc/04_사용방법.md`의 API 레퍼런스를 참고하세요.

## 저장소 구조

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
├── doc/                 # 사용 문서 (설계안 요약, 스킬 목록, 인수인계, 사용방법)
├── skills/              # 작업용 스킬 (frontend-design, webapp-testing, docx, pdf …)
└── docker-compose.yml
```

## 웹 화면 (6개)

1. **프로젝트 대시보드** — 작품 목록, 진행 상태, 승인 대기 항목
2. **원작 관리** — 업로드, 줄거리 입력, 챕터 관리, 분석 결과
3. **캐릭터·세계관 관리** — 바이블, 외형 이미지, 의상, 장소, 버전 관리
4. **에피소드·콘티** — 장면/컷 순서, 카메라 구도, 연기 지시
5. **이미지·영상 제작** — 프롬프트 편집, ComfyUI 실행, 결과 비교, 재생성
6. **검수·승인** — 승인/반려, 버전 비교, 제작 이력

## 개발 우선순위 (MVP 체크리스트)

### Phase 1 — 소설을 영상 제작 설계서로 변환하는 에이전트

- [ ] 웹에서 작품 프로젝트 생성
- [ ] 소설 파일 업로드 및 간단한 줄거리 입력
- [ ] LLM(OpenAI 호환 API) 연결
- [ ] 소설 분석 및 작품 설정 JSON 생성
- [ ] 캐릭터 바이블 및 세계관 생성 (버전 관리 포함)
- [ ] 에피소드·장면·컷 분할
- [ ] Flux/Wan 프롬프트 자동 생성
- [ ] 단계별 승인 및 수정 이력 관리

### Phase 2 — 실제 생성 연동

- [ ] ComfyUI 이미지 생성 연결 (캐릭터 기준 이미지 → 장면 키프레임)
- [ ] ComfyUI 영상 생성 연결 (승인된 이미지 기반 I2V)
- [ ] 연속성 검수 (얼굴·의상·소품·공간·조명 비교, 수정 대상 자동 제안)

> **첫 번째 개발 단위**: 소설 파일 또는 줄거리를 입력하면 작품 분석 결과가 생성되고,
> 사용자가 승인하면 캐릭터 바이블과 세계관 설정이 만들어지는 웹 애플리케이션.

## 사용 가능한 스킬 (skills/ 폴더)

| 스킬 | 사용 시점 |
|---|---|
| `frontend-design` | Next.js 관리 화면·승인 화면 등 UI를 만들거나 개선할 때 |
| `webapp-testing` | 웹 애플리케이션을 브라우저로 테스트할 때 (Playwright) |
| `docx` | 원작 DOCX 파일을 읽거나, 설정서/콘티 문서를 DOCX로 내보낼 때 |
| `pdf` | 원작 PDF 파일을 읽거나, 결과물을 PDF로 내보낼 때 |
| `claude-api` | LLM 호출 코드(`llm_service`)를 작성·수정할 때 API 사용법 참고 |
| `skill-creator` | 드라마 파이프라인 전용 스킬(예: story-analysis, character-bible, shot-prompt)을 새로 만들거나 개선할 때 |

## 빠른 시작 (Quick Start)

상세한 설치·실행 방법은 [`doc/04_사용방법.md`](doc/04_사용방법.md)를 참고하세요.

```powershell
# 1) 백엔드 설치
cd d:\source\aidramaagent
python -m venv .venv
.\.venv\Scripts\Activate
pip install -r backend\requirements.txt

# 2) 서버 실행 (반드시 저장소 루트에서 패키지 형태로)
uvicorn backend.main:app --reload
```

- **DB**: SQLite 기본 (`backend/app.db` 자동 생성), `DATABASE_URL`로 변경 가능
- **LLM**: `LLM_API_KEY`를 설정하지 않으면 **mock 모드**로 동작 — API 키 없이 전체 파이프라인 검증 가능
- **프론트엔드**: `frontend/`에서 Next.js 실행

## 참고 문서

| 문서 | 내용 |
|---|---|
| [`agents.md`](agents.md) | 작업 지침 (에이전트 역할, 승인 파이프라인, 작업 규칙) |
| [`설계안/AI 드라마 제작 에이전트 설계안 4173c356cca6805fb3f2c38b5e821be7.md`](설계안/AI%20드라마%20제작%20에이전트%20설계안%204173c356cca6805fb3f2c38b5e821be7.md) | 전체 설계안 (요구사항, 아키텍처, ComfyUI 연동, 개발 계획) |
| [`doc/01_설계안_요약.md`](doc/01_설계안_요약.md) | 설계 핵심 요약 |
| [`doc/02_스킬_목록.md`](doc/02_스킬_목록.md) | 스킬 사용 시점 |
| [`doc/03_인수인계_가이드.md`](doc/03_인수인계_가이드.md) | 현재 상태와 다음 단계 (Phase 2: ComfyUI 연동) |
| [`doc/04_사용방법.md`](doc/04_사용방법.md) | 설치·실행·API 레퍼런스 |

