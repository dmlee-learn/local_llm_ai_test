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

### G-008 FastAPI 반환 타입 어노테이션과 실제 반환 값 일치 — 2026-12-01
  - FastAPI는 함수 반환 타입 어노테이션(`-> X`)을 **response 모델 검증**에 사용한다. 어노테이션이 `dict`인데 실제로 `list`를 반환하면 LLM 등 외부 의존이 정상 응답해도 `ResponseValidationError`(500)가 발생한다. (P-009 참고)
  - LLM 출력처럼 **형식이 가변**한 값을 반환할 때는 어노테이션을 실제 반환 유형(`list`/`dict`)과 정확히 일치시키고, 방어적 타입 분기(`isinstance`)를 함께 둔다.
  - 500이 `serialize_response`/`ResponseValidationError`에서 나오면 **로직 버그가 아니라 반환 타입 불일치**를 먼저 의심한다.

### G-009 ComfyUI 워크플로 — 출력 노드 필수 & 실모델 체크포인트명 확인 — 2026-12-01
  - ComfyUI `POST /prompt`는 **출력 노드(SaveImage/PreviewImage/SaveAnimatedPNG 등)가 없으면** `prompt_no_outputs`(400)을 반환한다. KSampler만 있는 워크플로는 실패한다. (P-010 참고)
  - 워크플로의 체크포인트/모델 파일명(`ckpt_name`/`unet_name`)은 **대상 ComfyUI의 `/object_info`로 실물 파일명을 확인**한 뒤 써야 한다. 예제 JSON의 이름이 설치 환경과 다를 수 있다.
  - `CheckpointLoaderSimple` 출력 인덱스: MODEL=0, CLIP=1, VAE=2. `CLIPTextEncode`는 `clip` 입력 연결 필수.

### G-010 스키마-ORM 필드 타입 정합 — 2026-12-01
  - Pydantic 스키마(`api_schemas.py`)의 필드 타입은 **ORM(`db_models.py`)의 컬럼 타입과 정확히 일치**해야 한다. `Shot.camera`는 ORM에서 `JSON`→`dict`인데 스키마에서 `str`으로 적어두면 `model_validate`(from_attributes) 시 `ValidationError`가 발생한다. (P-012 참고)
  - **Pydantic 스키마에서 ORM 개체를 참조할 때** `from ..models import X`를 직접 import하면 순환 참조가 생길 수 있다. `TYPE_CHECKING` 블록 안에서 import하고, `from __future__ import annotations`와 함께 **쿼티드 타입**(`"Episode"`) 또는 언쿼티드(`Episode`)를 사용한다. ruff는 언쿼티드 권장(UP037).

### G-011 LLM 호출 타임아웃 & 느린 모델 대응 — 2026-12-01
  - 로컬 LLM(Qwen 27B 등)은 추론에 1~3분 소요된다. `llm_service` 타임아웃이 120초면 `ReadTimeout` → 프론트엔드 `Failed to fetch`. 느린 모델 환경은 **300초**로 여유를 둔다.
  - 프론트엔드 `api.ts`의 `request`는 `fetch` 자체를 try/catch로 감싸 **네트워크 오류(백엔드 미기동/CORS/타임아웃)를 "Failed to fetch"가 아닌 원인 포함 메시지로** 변환한다.

### P-013 스토리보드 탭 — ShotOut.asset_id 추가
- **날짜**: 2026-12-01
- **증상**: 시나리오 장면별 스토리보드(글+이미지) UI가 없어 이미지 생성 결과를 시나리오 맥락에서 볼 수 없음.
- **원인**: ShotOut 스키마에 asset 참조 필드가 없어 프론트엔드가 각 컷의 생성 이미지 URL을 알 수 없음.
- **수정**:
  - `backend/schemas/api_schemas.py`: ShotOut에 `asset_id: int | None = None` 추가
  - `backend/api/script.py` list_scripts: Asset 테이블에서 해당 프로젝트의 image kind assets를 조회해 shot_id→asset_id 매핑 후 ShotOut에 채움
  - `frontend/lib/api.ts`: ShotOut interface에 `asset_id: number | null` 추가
  - `frontend/components/StoryBoardTab.tsx`: 에피소드→장면→컷 스토리보드 컴포넌트 (이미지+텍스트 카드, 미생성 플레이스홀더)
  - `frontend/app/projects/[id]/page.tsx`: 스토리보드 탭 추가 (시나리오·콘티와 이미지·영상 제작 사이)
  - `frontend/components/ProductionTab.tsx`: FlatShot.camera 타입 string|null→Record<string,string>|null 정합 (TypeScript 에러 수정)
- **검증**: check.ps1 3단계 통과 (ruff/pytest/eslint), tsc --noEmit 통과, Playwright 스크린샷으로 UI 렌더링 확인

### G-008 SQLAlchemy JSON 컬럼 변경 추적 — 2026-12-01
- SQLAlchemy의 `JSON` 컬럼은 **in-place 변경을 추적하지 못한다**. `dict[key] = value` 또는 `list.append()`로 수정한 뒤 `db.commit()`해도 DB에 반영되지 않는다.
- **수정 방법**: `sqlalchemy.orm.attributes.flag_modified(obj, "col")`을 호출하거나, 새 리스트를 대입한 후 `flag_modified`를 함께 사용한다.
- **예**: `p.style_presets` (JSON) 수정 시 → `presets = list(p.style_presets); ...; p.style_presets = presets; flag_modified(p, "style_presets"); db.commit()`
### G-009 자산(Asset) URL 통일 — 2026-12-02
- **자산 서빙은 `GET /api/assets/{asset_id}` 단일 엔드포인트**로만 제공한다. `GET /api/storage/{file_path}`는 존재하지 않는다.
- 프론트엔드에서 자산 이미지를 표시할 때 **항상 `assetUrl(assetId)`** (`lib/api.ts`의 export 함수)를 사용한다.
- **실수 예**: `BibleTab.tsx`에서 `a.file_path`를 직접 조합해 `/api/storage/${a.file_path}`를 호출 → 404 → 이미지 미표시.
- **수정**: `BibleTab.tsx`의 로컬 `assetUrl`을 `a.id` 기반으로 변경 → `/api/assets/${a.id}`.
- **원칙**: 파일 경로를 직접 URL에 조합하지 말고, 자산 ID를 기준으로 백엔드 엔드포인트를 호출한다.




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


### P-009 시나리오 분해 500 — FastAPI 반환 타입 어노테이션 불일치
- **날짜**: 2026-12-01
- **증상**: `POST /api/projects/{id}/script/breakdown`이 LLM 정상 응답(62초) 후에도 `500 Internal Server Error` 반환. `ResponseValidationError: dict_type, loc=('response',), msg=Input should be a valid dictionary`.
- **원인**: `breakdown` 함수 반환 타입 어노테이션 `-> dict`인데 `break_down_script`가 **list**를 반환. FastAPI `serialize_response`에서 list를 dict로 검증 실패.
- **수정**: `backend/api/script.py` `breakdown` 반환 타입 `-> dict` → `-> list`. `backend/agents/script_agent.py` `break_down_script` 반환 타입 `list` 일치 + LLM이 list 최상위 반환 케이스 대비 `isinstance` 분기 추가.
- **검증**: 재실행 시 `breakdown 200, 62.2s, 에피소드 1, EP1 scenes 3`. `check.ps1` 통과.
- **교훈** → G-008

### P-010 ComfyUI T2I prompt_no_outputs — 출력 노드 누락 & 체크포인트명 불일치
- **날짜**: 2026-12-01
- **증상**: 실 ComfyUI(8001) T2I 생성 시 `400 Bad Request` — `prompt_no_outputs`.
- **원인**: ① `image.json`에 KSampler만 있고 **출력 노드(SaveImage) 없음**. ② 체크포인트명 `flux-dev-fp8.safetensors`인데 실물 `flux1-dev-fp8.safetensors`. ③ `CLIPTextEncode`에 `clip` 입력 연결 누락.
- **수정**: `image.json`을 `KSampler → VAEDecode → SaveImage` 구조로 재구성, 체크포인트 실물값 교체, clip 연결.
- **검증**: ComfyUI `/prompt` 200 + `/history`에서 PNG(1024×576, success) 확인. 백엔드 job SUCCEEDED → asset 서빙 200 (유효 PNG 서명).
- **참고**: 실 ComfyUI의 Wan I2V 모델은 설치되어 있으나 `WanImageToVideo` 시그니처(MODEL 입력 없음) 때문에 기존 `wan_i2v.json`(`WanI2V` 클래스)는 불일치 — I2V 워크플로 별도 정비 필요.
- **교훈** → G-009

### P-011 시나리오 분해 "Failed to fetch" — LLM ReadTimeout + 네트워크 오류 메시지
- **날짜**: 2026-12-01
- **증상**: 시나리오 콘티에서 분해 실행 시 브라우저에 `Failed to fetch`만 표시. 백엔드 로그 `httpx.ReadTimeout: timed out`.
- **원인**: ① `llm_service` 기본 타임아웃 120초가 로컬 Qwen 27B 추론(1~3분)에 부족. ② `api.ts`가 fetch 실패를 `Failed to fetch`로 노출.
- **수정**: `llm_service.py` 기본 타임아웃 120 → 300초. `api.ts` `request`에서 fetch를 try/catch로 감싸 네트워크 오류 시 원인 포함 메시지로 변환.
- **검증**: 재실행 시 breakdown 200(62s). `LLMService()` timeout=300.0 확인.
- **교훈** → G-010

### P-012 시나리오 저장 500 — ScriptOut.from_episode 누락 + ShotOut.camera 타입 불일치
- **날짜**: 2026-12-01
- **증상**: 시나리오 분해 후 저장(`POST /api/projects/{id}/script/save`) 시 `500`. ① `AttributeError: from_episode` — `ScriptOut`에 `from_episode` classmethod 없음. ② `ValidationError: camera Input should be a valid string` — `ShotOut.camera`가 `str`인데 ORM은 `JSON`/`dict`.
- **원인**: ① `ScriptOut.from_episode` 미정의 (script.py가 호출). ② 스키마-ORM 필드 타입 불일치.
- **수정**: ① `ScriptOut.from_episode(cls, ep: Episode)` 추가 (`TYPE_CHECKING` import). ② `ShotOut.camera` → `dict | None`. ③ `api.ts` `ShotOut.camera` → `Record<string,string> | null`. ④ `ProductionTab` camera 렌더링 `JSON.stringify`. ⑤ `ScriptTab` `breakdown()`이 분해 후 `saveScript` 호출로 즉시 DB 저장, 중복 `save` 버튼 제거.
- **검증**: `check.ps1` 통과. `POST /script/save` 201, `GET /script` 저장 확인.
- **교훈** → G-010, G-011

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

**수정 — 2026-12-01 shots.camera 문자열 레거시 데이터 → 500 (P-014 테스트 중 발견)**:
- 증상: `GET /projects/{id}/script`에서 일부 프로젝트(17, 15, 14, 13, 12, 11, 10) 500 — `pydantic ValidationError: scenes.0.shots.0.camera: Input should be a valid dictionary, input_value='wide', input_type=str`
- 원인: LLM 분해 결과 중 `camera`가 dict(`{shot_size, angle, movement}`)가 아닌 **"wide" 같은 문자열**로 저장된 레거시 데이터. 모델은 `Mapped[dict | None]`(JSON 컬럼)이라 str도 저장 가능하고, 조회 시 `ShotOut.camera: dict | None` 검증에서 실패
- 수정:
  1. DB 일괄 마이그레이션: str camera → `{"shot_size": "<value>"}` (shots 11건)
  2. `backend/api/script.py` save 경로: LLM이 다시 str을 돌려줄 수 있어 `isinstance(cam, str)` → `{"shot_size": cam}`으로 정규화 (방어)
- 교훈: LLM 산출물을 DB에 저장할 때 **모델 컬럼 타입(dict)과 LLM 출력 타입(str/dict 혼용)이 다를 수 있다** — 저장 경계에서 정규화하는 게 조회 경로 500을 예방한다

**P-014 (2026-12-01) — 스토리보드 탭 + 일괄 생성(모두 뽑기)**:
- `backend/api/generate.py`: `POST /projects/{id}/generate/batch` — 선택 shot id 목록 일괄 처리. `_ensure_prompts` 헬퍼: shot에 image/video prompt가 없으면 캐릭터 바이블·세계관 조회 후 LLM으로 자동 생성 → ComfyUI job 등록. 응답: `BatchGenerateOut` (shot_id별 job_id/error).
- `backend/schemas/api_schemas.py`: `BatchGenerateRequest` (shot_ids), `BatchShotResult` (shot_id, job_id, error), `BatchGenerateOut` (results) 추가
- `frontend/lib/api.ts`: `batchGenerate(projectId, shotIds)` + `BatchShotResult`/`BatchGenerateOut` 타입 추가
- `frontend/components/StoryBoardTab.tsx` 신규 — 에피소드→장면→컷 트리 구조로 스토리보드 표시 (카메라 배지/액션/캐릭터 코드/이미지 썸네일). "모두 뽑기" 버튼: 전체 shot에 `batchGenerate` 호출 → `Map<shotId, {job_id, status, error}>` 추적 → 4초 폴링(job 상태) → SUCCEEDED/FAILED 배지 + 진행률 (done/total) → 완료 시 리로드
- `page.tsx`: "스토리보드" 탭 추가 (시나리오·콘티 → 이미지·영상 제작 사이)
- 검증: `tsc --noEmit` 통과, `scripts/check.ps1` 3단계 전부 통과 (ruff clean / pytest 3 passed / next lint warning 3건 — 기존 layout·ProductionTab·StoryBoardTab img 관련, error 0)
- **교훈**: PowerShell에서 TSX(jsx/제너릭/따옴표 혼용) 파일 생성 시 heredoc 이스케이프가 깨져 `node -e` 인라인 또는 `.tmp/*.js` 스크립트로 파일 작성하는 방식이 안전

### P-015 테스트가 프로덕션 DB 오염 — conftest.py의 clean_db fixture가 실제 DB 참조
- **날짜**: 2026-12-02
- **증상**: `test/api/` 통합 테스트 실행 후 프로덕션 DB(`storage/app.db`)의 `projects` 테이블이 비어있음. `storage/projects/`에 고립 파일 디렉터리(11, 15, 17)만 남아있고 DB 메타데이터는 없음.
- **원인**: `test/api/conftest.py`의 `clean_db` fixture가 `backend/database.py`의 `engine`(실제 `storage/app.db`)을 직접 참조하고 `DELETE`로 테이블을 비웠음. `check.ps1`에서 `backend/tests`와 `test/api`를 같은 pytest 프로세스에서 실행하면, `backend/tests`에서 만든 데이터가 `test/api`의 `clean_db`에 의해 삭제됨.
- **수정**: `conftest.py`를 `sys.path` 설정만 하는 최소한의 파일로 축소. DB 격리는 `test_batch_api.py`의 `client` fixture가 전적으로 책임지도록 변경 (임시 SQLite + `app.dependency_overrides`).
- **검증**: `check.ps1` 통과 (8 passed). 프로덕션 DB는 더 이상 오염되지 않음.
- **교훈**: `conftest.py`의 `autouse` fixture가 프로덕션 리소스를 참조하면 안 됨. DB 격리는 테스트 파일의 fixture에서 임시 DB를 만들어 `app.dependency_overrides`로 주입하는 방식으로만 한다.

**참고**:
- 백엔드 `BibleOut`은 `entity_type`(character|world_setting) / `content`(dict) 구조.
- `ProjectCreate`는 `title` 필드를 요구 (`name` 아님).
- 이 저장소 파일은 CRLF — 편집 전 G-007 확인.
- 승인 decision은 `APPROVED`/`REJECTED`/`REVISION` (entity 상태 갱신: REJECTED→REJECTED 등).
