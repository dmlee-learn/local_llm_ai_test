# Feature Map (에이전트 공유 어휘 및 시스템 지도)

> 에이전트가 UI 요소나 API 경로를 추측하지 않도록 공식 명칭과 진입점을 정의합니다.
> 현재 코드베이스 상태(2026-11 기준)를 반영하며, 기능을 추가·수정할 때 이 맵도 함께 갱신한다.

## Backend API (FastAPI)

| 기능 영역 | 공식 명칭 | 진입점 (파일/경로) | 핵심 불변성 (절대 깨지면 안 되는 규칙) |
| :--- | :--- | :--- | :--- |
| 프로젝트 관리 | `Project` CRUD | `backend/api/projects.py` → `/api/projects` | DELETE 시 관련 데이터(에피소드/장면/컷, 바이블, 자산, 프롬프트, Job, 승인 기록)와 저장소 디렉터리(`storage/projects/{id}`)를 함께 삭제한다 |
| 원작 문서 등록 | `SourceDocument` | `backend/api/documents.py` → `/api/projects/{id}/documents` | 텍스트 등록 + 파일 업로드(`.txt/.md/.docx/.pdf`). 본문 추출 실패 시 400 |
| 원작 분석 | Story Agent (`analyze_source`) | `backend/api/bible.py` → `POST /api/projects/{id}/bible/analyze` | **DB에 저장하지 않고 결과만 반환** — 사용자가 확인한 뒤 `/build` 호출로 확정된다. 원작 텍스트가 없으면 400 |
| 바이블 생성 | Character/World Agent (`build_bible`) | `backend/api/bible.py` → `POST .../bible/build`, `GET .../bible/characters`, `GET .../bible/world` | 캐릭터·세계관은 **버전 관리**로 저장한다. `/world`는 최신 버전만 반환, 없으면 400 |
| 시나리오 분할 | Director Agent | `backend/api/script.py` → `POST .../script/breakdown`, `POST .../script/save`, `GET .../script` | 에피소드→장면→컷 구조를 생성한다. 저장 시 캐릭터가 없으면 400 (바이블 build 선행 필요) |
| 컷 프롬프트 생성 | Production Agent (`make_prompts`) | `backend/api/generate.py` → `POST /api/projects/{id}/generate/prompts` | 1개 컷의 image/video 프롬프트를 `Prompt`에 **새 버전**으로 저장한다. 최신 캐릭터 바이블 + 세계관 요약 사용, 프로젝트 불일치 시 403 |
| ComfyUI 생성 | `Job` / `Asset` | `backend/api/generate.py` → `POST /api/projects/{id}/generate` | 모든 실패는 Job **FAILED** 상태로 입력값·오류 로그를 보존한다 (재실행 가능). 성공 시 Asset 저장 후 shot/job 연결. 프롬프트가 없으면 400 |
| 승인 관리 | `ApprovalRecord` | `backend/api/approvals.py` → `POST/GET /api/approvals` | entity_type: `world_setting`\|`character`, decision: `APPROVED`\|`REJECTED`\|`REVISION`. 승인 = 해당 설정 버전 확정(상태 갱신) |
| LLM 설정 | Settings | `backend/api/settings.py` → `GET/PUT /api/settings/llm` (웹 UI용 무접두사 등록 포함) | API 키는 환경변수로 관리하며 코드에 하드코딩하지 않는다 |

## Frontend (Next.js)

| 기능 영역 | 공식 명칭 | 진입점 (파일/경로) | 핵심 불변성 (절대 깨지면 안 되는 규칙) |
| :--- | :--- | :--- | :--- |
| 프로젝트 대시보드 | `/` 페이지 | `frontend/app/page.tsx` | 프로젝트 목록·생성·삭제, 설정 화면 링크 |
| 원작 관리 탭 | `DocumentsTab` | `frontend/components/DocumentsTab.tsx` (`/projects/[id]` 탭) | 텍스트 추가 + 파일 업로드 (`.txt/.md/.docx/.pdf`) |
| 분석 탭 | `AnalysisTab` | `frontend/components/AnalysisTab.tsx` | analyze(미저장) → 확인 후 bible build 순서로 실행한다 |
| 바이블 관리 탭 | `BibleTab` | `frontend/components/BibleTab.tsx` | 캐릭터 목록 + 세계관 설정을 최신 버전으로 표시한다 |
| 시나리오 탭 | `ScriptTab` | `frontend/components/ScriptTab.tsx` | breakdown/save 실행, 에피소드 구조 표시 |
| 설정 화면 | `/settings` 페이지 | `frontend/app/settings/page.tsx` | LLM base URL·모델·API 키 설정 |
| API 클라이언트 | `api.ts` | `frontend/lib/api.ts` | 프론트엔드의 모든 백엔드 통신은 이 단일 모듈을 경유한다 |

## 미구현 (백엔드 전용 / 계획)

- **승인 UI**: `/api/approvals` API는 존재하지만, 이를 사용하는 프론트엔드 화면이 없다.
- **ComfyUI 생성 UI**: `/generate` API는 존재하지만, 프롬프트 편집·생성 실행 화면은 없다 (Phase 2).
- **컷 단위 편집 UI**: 장면/컷 구조는 API로만 관리되며, 컷별 카메라·연기 지시 편집 화면은 없다.

