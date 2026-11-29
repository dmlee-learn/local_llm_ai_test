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

