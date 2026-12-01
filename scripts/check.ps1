# AI 드라마 제작 에이전트 — 통합 체크 스크립트
# 사용법: .\scripts\check.bat  (또는 powershell -File scripts\check.ps1)

$ErrorActionPreference = "Stop"

# UTF-8 출력 인코딩 설정 (한글 깨짐 방지)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

# 워크스페이스 루트(이 스크립트는 scripts/ 폴더에 있으므로 한 단계 위)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$VenvPytest = Join-Path $Root ".venv\Scripts\pytest.exe"
$VenvPip    = Join-Path $Root ".venv\Scripts\pip.exe"
$VenvRuff   = Join-Path $Root ".venv\Scripts\ruff.exe"

$Failed  = $false
$Skipped = @()

function Write-Step { param([string]$Msg) Write-Host "`n==> $Msg" -ForegroundColor Cyan }

# ------------------------------------------------------------------
# 1. Python 정적 분석 (ruff — 없으면 .venv에 자동 설치)
# ------------------------------------------------------------------
Write-Step "1/3 [Static Analysis] ruff check backend/"
if (-not (Test-Path $VenvRuff)) {
    Write-Host "ruff가 .venv에 없습니다 — 자동 설치 중..." -ForegroundColor Yellow
    & $VenvPip install ruff
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] ruff 설치 실패." -ForegroundColor Red
        exit 1
    }
}
& $VenvRuff check backend/
if ($LASTEXITCODE -ne 0) { $Failed = $true }

# ------------------------------------------------------------------
# 2. Python 테스트 (pytest) — 필수 단계
# ------------------------------------------------------------------
Write-Step "2/3 [Test] pytest backend/tests/ test/api/"
if (-not (Test-Path $VenvPytest)) {
    Write-Host ".venv\Scripts\pytest.exe를 찾을 수 없습니다." -ForegroundColor Red
    exit 1
}
& $VenvPytest backend/tests test/api -v
if ($LASTEXITCODE -ne 0) { $Failed = $true }

# ------------------------------------------------------------------
# 3. 프론트엔드 린트 (eslint — node_modules가 있으면 실행, 없으면 스킵)
# ------------------------------------------------------------------
Write-Step "3/3 [Frontend Lint] eslint app components lib"
$NodeModules = Join-Path $Root "frontend\node_modules"
if (Test-Path $NodeModules) {
    Push-Location (Join-Path $Root "frontend")
    & node "node_modules\eslint\bin\eslint.js" app components lib
    if ($LASTEXITCODE -ne 0) { $Failed = $true }
    Pop-Location
} else {
    Write-Host "frontend\node_modules가 없어 스킵합니다. (cd frontend; npm install)" -ForegroundColor Yellow
    $Skipped += "eslint"
}

# ------------------------------------------------------------------
# 요약
# ------------------------------------------------------------------
Write-Host ""
if ($Failed) {
    Write-Host "[FAIL] 체크 실패 — 위 오류를 확인하세요." -ForegroundColor Red
    exit 1
}
elseif ($Skipped.Count -gt 0) {
    Write-Host "[PASS] 모든 체크 통과. (스킵: $($Skipped -join ', '))" -ForegroundColor Green
}
else {
    Write-Host "[PASS] 모든 체크 통과." -ForegroundColor Green
}
exit 0
