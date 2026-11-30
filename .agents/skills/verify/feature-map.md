# Feature Map (에이전트 공유 어휘 및 시스템 지도)

> 에이전트가 UI 요소나 API 경로를 추측하지 않도록 공식 명칭과 진입점을 정의합니다.
> 현재 코드베이스 상태(2026-11 기준)를 반영하며, 기능을 추가·수정할 때 이 맵도 함께 갱신한다.

## Backend API (FastAPI)

| 기능 영역 | 공식 명칭 | 진입점 (파일/경로) | 핵심 불변성 (절대 깨지면 안 되는 규칙) |
| :--- | :--- | :--- | :--- |
| 프로젝트 관리 | `Project` CRUD | `backend/api/projects.py` → `/api/projects` (list/detail에 `pending_reviews` 포함) | DELETE 시 관련 데이터(에피소드/장면/컷, 바이블, 자산, 프롬프트, Job, 승인 기록)와 저장소 디렉터리(`storage/projects/{id}`)를 함께 삭제한다 |
| 원작 문서 등록 | `SourceDocument` | `backend/api/documents.py` → `/api/projects/{id}/documents` | 텍스트 등록 + 파일 업로드(`.txt/.md/.docx/.pdf`). 본문 추출 실패 시 400 |
| 원작 분석 | Story Agent (`analyze_source`) | `backend/api/bible.py` → `POST /api/projects/{id}/bible/analyze` | **DB에 저장하지 않고 결과만 반환** — 사용자가 확인한 뒤 `/build` 호출로 확정된다. 원작 텍스트가 없으면 400 |
| 바이블 생성 | Character/World Agent (`build_bible`) | `backend/api/bible.py` → `POST .../bible/build`, `GET .../bible/characters`, `GET .../bible/world` | 캐릭터·세계관은 **버전 관리**로 저장한다. `/world`는 최신 버전만 반환, 없으면 400 |
| 시나리오 분할 | Director Agent | `backend/api/script.py` → `POST .../script/breakdown`, `POST .../script/save`, `GET .../script` | 에피소드→장면→컷 구조를 생성한다. 저장 시 캐릭터가 없으면 400 (바이블 build 선행 필요) |
| 컷 프롬프트 생성 | Production Agent (`make_prompts`) | `backend/api/generate.py` → `POST /api/projects/{id}/generate/prompts` | 1개 컷의 image/video 프롬프트를 `Prompt`에 **새 버전**으로 저장한다. 최신 캐릭터 바이블 + 세계관 요약 사용, 프로젝트 불일치 시 403 |
| ComfyUI 생성 (T2I·I2V) | `Job` / `Asset` | `backend/api/generate.py` → `POST /api/projects/{id}/generate`, `GET .../generate/jobs/{job_id}`, `GET .../generate/assets?shot_id=` | **비동기** — Job(PENDING)을 만들어 즉시 201 반환하고 BackgroundTasks로 실행. 모든 실패는 Job **FAILED** 상태로 입력값·오류 로그 보존(재실행 가능). 성공 시 Asset 저장 후 shot/job 연결. 프롬프트 없으면 400. `seed`(재생성 일관성)·`reference_image_id`(I2V 입력) 지원. 워크플로: `env(COMFYUI_WORKFLOW_{KIND})` > `backend/workflows/{name}.json` (image→image.json, video→wan_i2v.json) |
| I2V 입력 이미지 서빙 | `serve_i2v_input` | `backend/api/generate.py` → `GET /i2v_input/{key}.png` | `_stage_reference_image`가 참조 asset 바이트를 임시 디렉터리 스테이징 → ComfyUI LoadImage가 이 URL(`COMFYUI_INPUT_CALLBACK_BASE`, 기본 `http://127.0.0.1:8000`)로 fetch. 파일 없으면 404 |
| 자재 서빙 | `Asset` 파일 | `backend/api/assets.py` → `GET /api/assets/{asset_id}?download=` | storage/projects/{id} 아래 저장 파일을 MIME 구분(이미지/영상) inline/attachment로 서빙. 파일 없으면 404 |
| 승인 관리 | `ApprovalRecord` | `backend/api/approvals.py` → `POST/GET /api/projects/{id}/approvals` | entity_type: `world_setting`\|`character`, decision: `APPROVED`\|`REJECTED`\|`REVISION`. 승인 = 해당 설정 버전 확정(상태 갱신) |
| LLM 설정 | Settings | `backend/api/settings.py` → `GET/PUT /api/settings/llm` (웹 UI용 무접두사 등록 포함) | API 키는 환경변수로 관리하며 코드에 하드코딩하지 않는다 |

## Frontend (Next.js)

| 기능 영역 | 공식 명칭 | 진입점 (파일/경로) | 핵심 불변성 (절대 깨지면 안 되는 규칙) |
| :--- | :--- | :--- | :--- |
| 프로젝트 대시보드 | `/` 페이지 | `frontend/app/page.tsx` | 프로젝트 목록·생성·삭제, 설정 화면 링크. 카드에 `pending_reviews` 승인 대기 뱃지 표시 |
| 원작 관리 탭 | `DocumentsTab` | `frontend/components/DocumentsTab.tsx` (`/projects/[id]` 탭) | 텍스트 추가 + 파일 업로드 (`.txt/.md/.docx/.pdf`) |
| 분석 탭 | `AnalysisTab` | `frontend/components/AnalysisTab.tsx` | analyze(미저장) → 확인 후 bible build 순서로 실행한다 |
| 바이블 관리 탭 | `BibleTab` | `frontend/components/BibleTab.tsx` | 캐릭터 목록 + 세계관 설정을 최신 버전으로 표시한다. 각 항목에 승인/반려 컨트롤(의견 입력)을 가진다 |
| 시나리오 탭 | `ScriptTab` | `frontend/components/ScriptTab.tsx` | breakdown/save 실행, 에피소드 구조 표시 |
| 검수·승인 탭 | `ApprovalsTab` | `frontend/components/ApprovalsTab.tsx` (`/projects/[id]` 탭) | 승인 이력(최신순) 표시: 결정/대상/버전/의견/승인자/시점 |
| 제작 탭 | `ProductionTab` | `frontend/components/ProductionTab.tsx` (`/projects/[id]` 탭) | 컷 선택 → 기존 프롬프트 자동 로드 → **직접 편집**(textarea) 또는 LLM 재생성(덮어쓰기 확인) → 시드 입력 + I2V 참조 이미지 선택(자동=최신 이미지/특정 asset) → ComfyUI 생성(T2I·I2V) → Job 2초 폴링 → 결과물 미리보기 → **연속성 검수**(LLM 대조, 불일치·수정 제안 표시). `assetUrl(id)`로 `/api/assets/{id}` 서빙 사용 |
| 설정 화면 | `/settings` 페이지 | `frontend/app/settings/page.tsx` | LLM base URL·모델·API 키 설정 |
| API 클라이언트 | `api.ts` | `frontend/lib/api.ts` | 프론트엔드의 모든 백엔드 통신은 이 단일 모듈을 경유한다 |
| 연속성 검수 | `ContinuityResult` | `backend/api/continuity.py` → `POST /api/projects/{id}/continuity/check?shot_id=`, `GET .../continuity/jobs/{job_id}` | **비동기 Job** — 컷의 image/video 프롬프트를 저장된 캐릭터 바이블·세계관과 대조해 얼굴/의상/소품/조명/공간 불일치+수정 제안. LLM 미설정 시 Job FAILED에 오류 보존. 프롬프트 없으면 400 |

## 미구현 (백엔드 전용 / 계획)



- **컷 단위 편집 UI**: 장면/컷 구조는 API로만 관리되며, 컷별 카메라·연기 지시 편집 화면은 없다.

