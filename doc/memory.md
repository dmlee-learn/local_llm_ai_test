# Memory — 교훈 & 문제 기록

> 이 워크스페이스에서 작업하는 AI 에이전트/개발자를 위한 **영속 메모 파일**이다.
> **작업을 시작하기 전에 반드시 이 파일을 읽고**, 작업 중 문제가 발생하면 여기에 기록한다.
> 목표: **같은 실수를 두 번 하지 않는다.**

## 사용법

1. 문제(버그, 설정 누락, 컨벤션 위반)가 발생하면 아래 **"문제 기록"** 에 항목을 추가한다 (날짜 / 증상 / 원인 / 수정).
2. 그 문제의 교훈이 일반화되면 **"지침"** 으로 승격하고, 기록 항목에서 해당 지침을 참조한다.
3. 작업 시작 전 "지침"을 확인해 과거 문제를 반복하지 않도록 한다.

## 지침

### G-001 API 경로 정합성 (프론트엔드 ↔ 백엔드) — 2026-11-28
- 프론트엔드(`frontend/lib/api.ts`)는 모든 비즈니스 API를 **`/api/...`** prefix로 호출한다 (AGENTS.md §7과 일치).
- FastAPI 라우터를 등록할 때 **최종 URL이 프론트엔드가 호출하는 경로와 일치하는지 반드시 확인**한다. `backend/main.py`의 비즈니스 라우터는 `/api` prefix로 통일 등록한다 (`app.include_router(router, prefix="/api")`).
- **검증 의무**: API 엔드포인트를 추가/수정하면 완료 전에 실제로 호출해(curl / TestClient) 404가 아닌 응답을 확인해야 한다. 로그에 `404 Not Found`가 보이면 "프론트엔드 경로 vs 라우터 prefix" 불일치를 먼저 의심한다.

### G-002 라우터 등록 검증 — 2026-11-28
- `backend/api/*.py`의 새 라우터를 만들면 **`main.py`에 import + `include_router`로 등록되었는지 반드시 확인**한다.
- **파일 존재 ≠ 엔드포인트 활성.** (P-002 참고)

### G-003 설정 단일 소스 & 런타임 재읽기 — 2026-11-28
- 환경 변수를 읽는 코드는 **`backend/config.py` 한 곳에만** 둔다. 다른 모듈에서 `os.environ`/`getenv`으로 직접 읽지 않는다 (P-003 참고).
- 런타임에 수정 가능한 설정(예: `config.json`)은 **모듈 로딩 시 1회 캐시하지 말고, 호출마다 재읽기**한다. 그래야 저장한 값이 재시작 없이 즉시 적용된다.
- 설정 API를 만들 때 **출처(source) 정보**를 함께 노출하면 "왜 이 값이 적용되는가" 디버깅이 쉬워진다 (file > env > default).

### G-004 check 스크립트 컨벤션 — 2026-11-29
- 저장소의 검증 단일 진입점은 `scripts/check.bat` → `check.ps1`. 새 검증(lint/테스트)을 추가할 때는 `check.ps1`에 **번호 매긴 단계**로 추가하고, 어느 단계든 실패하면 전체를 nonzero exit으로 만든다.
- `.venv`에 없을 수 있는 도구(예: ruff)는 스크립트가 **자동 설치**(`pip install`)하도록 한다. 항상 설치되어 있다고 가정하지 않는다.
- 알려진 비블로킹 경고: `next lint`가 `frontend/app/layout.tsx`에서 `no-page-custom-font`(create-next-app 템플릿의 Geist 폰트)를 informational warning으로 보고한다. `next lint` exit code는 0이므로 **실패로 취급하지 않는다**.
- PowerShell 스크립트의 한글 출력은 `Write-Host` 그대로 두면 인터랙티브 콘솔에서 정상 표시된다. (스크립트 외부에서 `Out-File -Encoding utf8` 등으로 리다이렉트할 때만 인코딩 아티팩트가 생길 수 있음 — 스크립트 자체의 문제가 아님.)

### G-005 lint 부채 처리 방식 — 2026-11-29
- ruff 실패가 대량(수십 개)으로 쌓여 있으면 **`ruff --fix`로 안전한 자동 수정을 먼저** 적용하고, 남은 수동 항목만 일괄 처리한다. (P-005 참고)
- **FastAPI 표준 패턴은 B008 면제**: `db: Session = Depends(get_db)`, `file: UploadFile = File(...)`는 의도된 패턴이므로 `ruff.toml`의 `[lint.flake8-bugbear] extend-immutable-calls = ["fastapi.Depends", "fastapi.File"]`로 처리한다. 코드에 noqa를 뿌리지 않는다.
- **Job 경계의 광범위 `except Exception`은 의도적** (agents.md 12번: 실패 시 입력값/오류 로그 보존). 이런 곳에는 `# noqa: BLE001` + 이유 설명 주석을 붙인다.
- lint 수정 후 반드시 `pytest backend/tests -v`로 회귀 확인한다. 특히 SQLAlchemy 모델(`db_models.py`)의 타입 어노테이션·forward reference가 자동 수정에 영향을 받을 수 있다.

### G-006 생성기 스크립트 실행 후 파일 상태 검증 — 2026-11-29
 - `setup_agent_env*.py` 같은 **에이전트 환경/파일 생성기를 실행한 뒤에는 반드시 `git status`로 예상치 못한 덮어쓰기가 없는지 확인**한다. (P-006 참고)
 - 생성기는 기존 커스터마이징 파일(`scripts/check.ps1`, `agents.md` 등)을 골격 템플릿으로 **덮어쓸 수 있다**. 실행 후 핵심 스크립트가 TODO 골격으로 회귀했다면 `git restore <file>`로 복원한다.
 - FastAPI 앱은 **`on_event` 대신 lifespan 핸들러**를 사용한다 (`contextlib.asynccontextmanager` + `FastAPI(..., lifespan=...)`). on_event는 deprecated이다. (P-007 참고)

### G-007 CRLF 파일 편집 전략 — 2026-11-29
 - 이 저장소의 텍스트 파일(특히 `frontend/` 하위)은 **CRLF 줄바꿈**을 사용한다. editor 도구의 old_text 매칭은 줄바꿈 문자까지 정확히 일치해야 하므로, LF 기반 old_text로 CRLF 파일을 편집하면 실패가 발생한다. (P-008 참고)
 - **대안**: ① 임시 파일에 새 전체 내용을 LF로 작성 → ② Python으로 CRLF 변환 후 대상 파일에 기록 → ③ 임시 파일 삭제. 부분 편집이 필요한 경우에도 먼저 read_files로 현재 내용과 줄바꿈을 확인한다.

## 문제 기록

### P-001 프로젝트 생성 404 — 프론트엔드/백엔드 API 경로 불일치
- **날짜**: 2026-11-28
- **증상**: Web UI에서 "프로젝트 생성" 클릭 → 로딩 스피너가 계속 회전. 백엔드 로그에 `GET /api/projects 404`, `POST /api/projects 404`.
- **원인**: 프론트엔드(`frontend/lib/api.ts`)는 `/api/projects`를 호출하는데, 백엔드 라우터가 `APIRouter(prefix="/projects")`로 prefix 없이 등록되어 실제 엔드포인트가 `/projects`였음.
- **수정**: `backend/main.py`에서 모든 비즈니스 라우터를 `/api` prefix로 통일 등록 (AGENTS.md §7 API 초안과 정합).
- **교훈** → G-001

### P-002 LLM 설정 페이지 404 — settings 라우터 미등록
- **날짜**: 2026-11-28
- **증상**: `backend/web/index.html`(LLM 설정 페이지)이 `/settings/llm`을 호출하는데 엔드포인트가 존재하지 않음.
- **원인**: `backend/api/settings.py` 파일은 존재했으나 `main.py`에 import되지 않고 `include_router`로 등록되지 않았음.
- **수정**: `main.py`에서 `settings_router`를 import + 등록 (`/api` prefix 없음 — index.html의 호출 경로와 일치).
- **교훈** → G-002

### P-003 저장된 LLM 설정이 env 변수에 밀려 적용되지 않음 — 우선순위 반전
- **날짜**: 2026-11-28
- **증상**: 프론트엔드 LLM 설정 페이지에서 API 키/Base/모델을 저장해도 실제 LLM 호출에는 반영되지 않음(재시작 필요). env 변수가 저장된 값을 덮어씀.
- **원인**: `backend/config.py`의 `get_llm_config()`가 필드별 해석 시 **env 우선**(`_env` → 파일 순서)으로 resolve했기 때문에 `PUT /settings/llm`이 `config.json`에 쓴 값이 런타임에서 무시됨. 또한 현재 값의 출처를 알 수 있는 API도 없음.
- **수정**:
   1. `_resolve()`을 **file > env > default** 우선순위로 변경. `config.json`은 호출마다 재읽기(캐시 없음) → 저장 즉시 적용, 재시작 불필요.
   2. `get_llm_sources()` 추가 — 필드별 출처(`"file" | "env" | "default"`).
   3. `GET /settings/llm`은 마스킹된 API 키 + 필드별 source 맵을 반환, `PUT /settings/llm`은 부분 merge 후 **평범한 config dict**를 반환 (source/masked는 GET 전용).
   4. 라우터는 `/api/settings/llm`(프론트엔드)과 legacy `/settings/llm`(index.html) 두 경로 모두 등록.
- **테스트**: `backend/tests/test_settings_priority.py` — 저장값이 env를 덮어씀 / 미변경 필드는 여전히 env 출처 / legacy 라우터 동작 (3개 통과). 루트 `conftest.py`로 `backend` 패키지 import 지원.
- **검증**: 코드베이스 전수 검색 결과 `LLM_*` env 변수를 직접 읽는 곳은 `backend/config.py`뿐이며, 설정을 캐시하는 다른 경로 없음.
- **교훈** → G-003


### P-004 check.ps1이 골격(skeleton) 스크립트 — 실제 lint/테스트 미연결
- **날짜**: 2026-11-29
- **증상**: `scripts/check.bat` 실행 시 TODO 안내만 출력하고 exit code 1로 종료. 정적 분석·테스트가 전혀 수행되지 않음.
- **원인**: `check.ps1`이 lint/테스트 명령을 연결하지 않은 골격 상태로 남아 있었음.
- **수정**: `scripts/check.ps1`에 실제 검증 단계 연결:
   1. `[Static Analysis] ruff check backend/` — `.venv`에 ruff가 없으면 자동 설치(`pip install ruff`) 후 실행.
   2. `[Test] pytest backend/tests/ -v`.
   3. `[Frontend Lint] next lint` (`frontend/` 디렉터리에서).
   - `.venv` 활성화, UTF-8 출력 인코딩 설정, 어느 단계든 실패 시 전체 nonzero exit.
- **검증**: `.\scripts\check.bat` → EXIT_CODE=0. ruff 통과 / pytest 3개 테스트 통과(0.38s) / next lint는 informational warning(`no-page-custom-font`)만 출력하고 exit 0.
- **교훈** → G-004

### P-005 백엔드 ruff lint 91개 오류 — check.bat 실패
- **날짜**: 2026-11-29
- **증상**: `scripts/check.bat`가 `[3/3] Static analysis` 단계에서 exit code 1로 종료. `ruff check backend/`가 91개 오류 보고(자동 수정 가능 ~70, 수동 필요 ~21).
- **원인**: 백엔드 코드에 누적된 기존 lint 부채 (unused import, placeholder 없는 f-string, mutable default 인자, 광범위 except, FastAPI `Depends`/`File` B008 등). check 스크립트 자체는 P-004에서 정상 연결 확인됨 — 순수한 코드 품질 실패.
- **수정**:
   1. `ruff --fix backend/`로 안전한 자동 수정 일괄 적용 (F401, F541, UP 계열 등).
   2. 수동 수정:
      - `backend/api/generate.py`: job 실패 경로의 `except Exception`을 `except (httpx.HTTPError, OSError)`로 좁힘(예외가 job에 기록된 뒤 재throw). ComfyUI 미연결 시 503이 아닌 500으로 올라가는 문제도 함께 해결.
      - `backend/api/generate.py`: 의도적 광범위 except에는 `# noqa: BLE001` + 이유 설명 주석 (agents.md 12번 — 실패 시 입력값/오류 로그 보존).
      - `ruff.toml`(신규): `[lint.flake8-bugbear] extend-immutable-calls = ["fastapi.Depends", "fastapi.File"]`로 FastAPI 표준 패턴 B008 면제.
- **검증**: `ruff check backend/` → `All checks passed!`, `pytest backend/tests -v` → 3 passed, `scripts/check.bat` → 3단계 전부 통과, `EXIT_CODE=0`.
- **교훈** → G-005

### P-006 에이전트 환경 생성기가 커밋된 check.ps1을 골격으로 덮어씀
 - **날짜**: 2026-11-29
 - **증상**: `scripts/check.bat` 실행 시 "1/2 [Static Analysis] ... TODO" 골격 출력만 나오고 lint/테스트가 전혀 수행되지 않음. P-004에서 해결했던 상태가 재발.
 - **원인**: 커밋(`dafe9e6`) 이후 `setup_agent_env-v4.py`(에이전트 환경 생성기 v4)가 실행되어 `scripts/check.ps1`을 TODO 골격으로 재생성(덮어쓰기), `agents.md`에는 AGENT-FOUNDATION 섹션을 추가. git status에서 ` M scripts/check.ps1`, ` M agents.md`, `?? setup_agent_env-v4.py`로 확인됨.
 - **수정**:
    1. `git restore scripts/check.ps1`로 커밋된 실제 3단계 스크립트(ruff+pytest+next lint) 복원.
    2. `agents.md`의 AGENT-FOUNDATION 추가는 파괴적(destroying)이 아닌 부가적이므로 유지.
 - **검증**: 복원 후 `scripts/check.bat` → 3단계 전부 통과 (ruff clean / pytest 3 passed / next lint informational warning만).
 - **교훈** → G-006

### P-007 FastAPI on_event deprecated 경고 — lifespan으로 마이그레이션
 - **날짜**: 2026-11-29
 - **증상**: `pytest` 실행 시 `backend/main.py:34`에서 `DeprecationWarning: on_event is deprecated, use lifespan event handlers instead`.
 - **원인**: `@app.on_event("startup")` 패턴은 FastAPI에서 비권장(deprecated)으로 전환됨.
 - **수정**: `backend/main.py`를 `contextlib.asynccontextmanager` 기반 `lifespan` 핸들러로 마이그레이션 (`FastAPI(..., lifespan=lifespan)`). startup 로직(`init_db()`)은 동일하게 유지.
 - **검증**: `pytest backend/tests -v` → 3 passed, on_event DeprecationWarning 소멸 (남은 경고는 site-packages 내부 StarletteDeprecationWarning — 우리 코드에서 수정 불가).

### P-008 api.ts 전체 재작성 실패 — CRLF 줄바꿈 불일치
 - **날짜**: 2026-11-29
 - **증상**: `frontend/lib/api.ts`를 백엔드 스키마에 맞춰 전체 교체하려 했으나 editor 도구가 old_text를 찾지 못해 실패.
 - **원인**: 파일이 CRLF 줄바꿈을 사용하는 반면 편집 요청의 old_text는 LF 기반이었음.
 - **수정**: 임시 파일(`_api_new.txt`)에 새 내용을 LF로 작성한 뒤 Python으로 CRLF 변환하여 `api.ts`에 기록, 임시 파일 삭제. 재작성 성공.
 - **교훈** → G-007

## 완료된 작업 — 2026-11-29 프론트엔드 검수·승인 UI + API 클라이언트 정합성

**완료**:
- `backend/schemas/api_schemas.py`: `SceneOut`에 `shots` 포함 (장면/컷 트리 표시용)
- `frontend/lib/api.ts` 전체 재작성 — 백엔드 엔드포인트·스키마와 정합:
  - `Project.title` (기존 `name` → `title`, ProjectCreate와 일치)
  - `BibleEntry.entity_type` / `content` (기존 `kind` / `data` → 수정, BibleTab 크래시 원인 제거용)
  - documents upload/text, bible analyze/build/characters/world, script breakdown/save/get, approvals list/create
  - 신규: `getProject`, `STATUS_LABEL`, `LLMSettings`/`SettingSource`/`AnalysisResult` 타입, `getLLMSettings`/`saveLLMSettings`, `breakdownScript` → `EpisodeOut[]`
- 신규 컴포넌트: `frontend/components/Stamp.tsx`, `frontend/components/PipelineRail.tsx`, `frontend/components/ApprovalsTab.tsx`
- 깨진 파일 일괄 정합: `app/page.tsx`(`projects`), `app/projects/[id]/page.tsx`(`getProject`), `app/settings/page.tsx`(LLM 설정 API + source badge 방어적 룩업), `AnalysisTab`(`analyzeSource`/타입), `DocumentsTab`(`DocumentOut`/`documents`), `ScriptTab`(`script`)
- `BibleTab.tsx`: `entry.content` 사용 + 각 캐릭터/세계관 항목에 **승인/반려 버튼 + 의견 입력** (api.submitApproval → 상태 갱신 후 자동 리로드)
- `app/projects/[id]/page.tsx`: **검수·승인 탭** 추가 (ApprovalsTab — 승인 이력 최신순: 결정/대상/버전/의견/승인자/시점)
- `scripts/check.ps1`: ruff를 `.venv\Scripts\ruff.exe` 경로로 직접 호출 (PATH 미등록 환경에서 `ruff` 커맨드 실패 방지)
- 검증: `tsc --noEmit` 통과, `npm run build` 통과 (5개 라우트), `scripts/check.ps1` 3단계 전부 통과 (ruff clean / pytest 3 passed / next lint informational warning만)
- TestClient로 엔드포인트 실측: `POST/GET /api/projects/{id}/approvals`, `GET /api/projects/{id}` 404/정상, `GET /api/settings/llm` 필드 정합

**다음 단계 (남은 MVP 갭)**:
- (없음 — Phase 1·2 핵심 기능 완료)

**완료 — 2026-11-29 I2V(승인 이미지 기반 영상 생성) + 워크플로 파일 관리**:
- `comfyui_service.py` — `generate()`에 `seed`·`image_url` 파라미터 추가. I2V 시 `LoadImage` 노드에 입력 이미지 URL 주입. 워크플로 로딩: `env(COMFYUI_WORKFLOW_{KIND})` > `workflows/{name}.json` (`_WORKFLOW_FILE`: image→image, video→wan_i2v). `_load_workflow_file` 신규 (env 없으면 파일 로드)
- `backend/workflows/` (신규) — `image.json`(Flux t2i), `wan_i2v.json`(Wan I2V), `flux_background.json`, `character_master.json` 예제 워크플로 (설계서 §6)
- `api/generate.py` — `GenerateRequest`에 `seed`(재생성 일관성)·`reference_image_id`(I2V 입력 이미지) 추가. `_stage_reference_image`: 참조 asset 바이트를 임시 디렉터리 스테이징 → ComfyUI가 `GET /i2v_input/{key}.png`로 fetch. `COMFYUI_INPUT_CALLBACK_BASE` env(기본 `http://127.0.0.1:8000`). `file://` 땜질 제거 → HTTP 서빙 엔드포인트로 교체
- `ProductionTab.tsx` — 시드 입력 + I2V 참조 이미지 선택(자동=최신 이미지 / 특정 asset), "영상 생성 (I2V)" 버튼
- `api.ts` — `generate`에 `seed`/`reference_image_id`
- 검증: TestClient 실측 — I2V 201(PENDING) → FAILED(ComfyUI 미연결 [WinError 10061], 예상 동작) / 잘못된 참조 400 / `_load_workflow_file('image'/'wan_i2v')` 노드 확인 / RUF012(ClassVar) 해결 / ruff·pytest·tsc·build 전부 통과
- **실측 (2026-11-30, Mock ComfyUI)**: `backend/mock_comfyui.py` 신규 — ComfyUI API 호환 Mock (`POST /prompt`→`prompt_id` 응답, `GET /history/{id}`→outputs, `GET /view`→PNG/MP4 서빙). ComfyUI API 스펙 수정: `prompt_id`를 **클라이언트 UUID가 아닌 `/prompt` 응답에서 수신** (`comfyui_service.generate`). 실측 결과: T2I(job=7, SUCCEEDED, asset=2) → I2V(job=8, SUCCEEDED, seed=42, reference_image_id=asset2, asset=3 video) → `GET /api/assets/{2,3}` 200 서빙 확인. 3개 서버(mock:8188, backend:8000, frontend:3000) 동시 실행·정리 완료

**완료 — 2026-11-29 연속성 검수 (Phase 2)**:
- `backend/schemas/continuity_schemas.py` (신규) — `ContinuityIssue`(category/severity/character/description/suggestion, 무효 값 기본값 강제)·`ContinuityResult` (LLM 출력 스키마 검증)
- `backend/agents/continuity_agent.py` (신규) — 컷의 image/video 프롬프트를 저장된 캐릭터 바이블(visual_identity·appearance)·세계관(조명·색상·공간)과 대조, 불일치+수정 제안. LLM 판단만 (원칙 §2-3 준수)
- `backend/api/continuity.py` (신규) — `POST /api/projects/{id}/continuity/check?shot_id=` (비동기 Job, PENDING 즉시 반환) + `GET .../continuity/jobs/{job_id}` 폴링. 프롬프트 없으면 400
- `main.py` — continuity_router 등록
- `ProductionTab.tsx` — "연속성 검수 (LLM)" 버튼 + 결과 패널 (일관 시 success/불일치 시 severity 뱃지·카테고리·설명·수정 제안), 2초 폴링
- `api.ts` — `checkContinuity`/`getContinuityJob` + `ContinuityResult`/`ContinuityIssue` 타입
- 검증: TestClient 실측 — check 201(PENDING) → 2초 후 FAILED(LLM 미설정, 오류 보존) / bad shot 400·404 / 스키마 무효 category·severity 강제확인 / ruff·pytest·tsc·build 전부 통과

**완료 — 2026-11-29 대시보드 승인 대기 수 + 프롬프트 직접 편집**:
- `GET /api/projects`·`GET /api/projects/{id}` 응답에 `pending_reviews` 추가 (REVIEW 상태 캐릭터+세계관 수, `ProjectOut` 스키마에 필드 추가)
- 대시보드(`app/page.tsx`) 프로젝트 카드에 "승인 대기 N" 뱃지 (0이면 비표시)
- `GET /api/projects/{id}/generate/prompts/{shot_id}` 신규 — 최신 image/video 프롬프트 조회
- `ProductionTab`: 컷 선택 시 기존 프롬프트 자동 로드, `<pre>` 읽기 전용 → **editable `<textarea>`** (LLM 생성 결과도 수정 가능), 생성 버튼은 프롬프트 비어있으면 비활성, LLM 재생성 시 덮어쓰기 확인 창
- 검증: TestClient 실측 — list/detail `pending_reviews` 2(REVIEW 캐릭터 1 + 세계관 1, APPROVED 제외), `GET prompts` 최신 버전(v2/video-v1) 반환

**완료 — 2026-11-29 ComfyUI 비동기 Job + 자재 서빙 + 제작 탭**:
- `POST /api/projects/{id}/generate` — Job(PENDING) 생성 후 즉시 201 반환, `BackgroundTasks`로 `_run_comfyui_job` 실행 (ComfyUI 폴링·Asset 저장은 별도 세션에서)
- `GET /api/projects/{id}/generate/jobs/{job_id}` — Job 상태·result·error·assets (프론트엔드 폴링용)
- `GET /api/projects/{id}/generate/assets?shot_id=` — 프로젝트/컷별 결과물 목록
- `GET /api/assets/{asset_id}?download=` — 저장된 파일 서빙 (inline/attachment, kind별 MIME)
- `POST /api/projects/{id}/generate/prompts/{shot_id}` — shot_id를 경로 파라미터로 (기존 함수 인자 방식 → REST 관례 정합)
- `frontend/components/ProductionTab.tsx` 신규 — 컷 목록 선택 → 프롬프트 생성(LLM) → 이미지/영상 생성 → Job 2초 간격 폴링 → 결과물 미리보기(이미지 `<img>`/영상 `<video>`)
- `api.ts`: `makeShotPrompts`/`generate`/`getJob`/`assets`/`assetUrl` + `JobOut`/`AssetOut`/`GenerateResult` 타입
- `page.tsx`: "이미지·영상 제작" 탭 추가 (시나리오·콘티 → 검수·승인 사이)
- 검증: TestClient 실측 — generate 201(PENDING) → 2초 후 job FAILED(COMFYUI_WORKFLOW_IMAGE 미설정, ComfyUI 미연결 환경 정상 동작) / assets 200 [] / job·asset 404 / prompts 없는 shot에 generate 400

**참고**:
- 백엔드 `BibleOut`은 `entity_type`(character|world_setting) / `content`(dict) 구조.
- `ProjectCreate`는 `title` 필드를 요구 (`name` 아님).
- 이 저장소 파일은 CRLF — 편집 전 G-007 확인.
- 승인 decision은 `APPROVED`/`REJECTED`/`REVISION` (entity 상태 갱신: REJECTED→REJECTED 등).
