# Windows equivalent of the Makefile. Example: .\make.ps1 eval -Cases smoke
param([Parameter(Mandatory)][string]$Target, [string]$Cases = "all", [string]$Config = "configs/eval/default.yaml", [int]$Repeats = 3, [string]$Incident)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
# Keep the virtual environment out of OneDrive, which would sync thousands of small files.
if (-not $env:UV_PROJECT_ENVIRONMENT) { $env:UV_PROJECT_ENVIRONMENT = "$HOME\venvs\clustermedic" }
function Invoke-Step { param([scriptblock]$Step) & $Step; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
switch ($Target) {
  "install" { Invoke-Step { py -3.12 -m uv sync } }
  "env"     { Invoke-Step { py -3.12 -m uv run python scripts/make_env.py } }
  "check"   { foreach ($t in "lint", "types", "test") { & $PSCommandPath $t; if ($LASTEXITCODE) { exit $LASTEXITCODE } } }
  "lint"    { Invoke-Step { py -3.12 -m uv run ruff check . }; Invoke-Step { py -3.12 -m uv run ruff format --check . } }
  "types"   { Invoke-Step { py -3.12 -m uv run mypy } }
  "test"    { Invoke-Step { py -3.12 -m uv run pytest -n 4 --cov --cov-fail-under=80 } }
  "eval"    { Invoke-Step { py -3.12 -m uv run clustermedic eval --cases $Cases --eval-config $Config --repeats $Repeats } }
  "smoke"   { Invoke-Step { py -3.12 -m uv run clustermedic eval --cases smoke --repeats 1 --out var/smoke --baseline bench/baseline.json } }
  "up"      { & $PSCommandPath env; Invoke-Step { docker compose up -d --build --wait } }
  "down"    { Invoke-Step { docker compose down } }
  "demo"    { & $PSCommandPath up; if ($LASTEXITCODE) { exit $LASTEXITCODE }; Invoke-Step { py -3.12 -m uv run python scripts/demo.py } }
  "load"    { Invoke-Step { py -3.12 -m uv run python tests/load/load_test.py } }
  "replay"  { Invoke-Step { docker compose run --rm worker replay $Incident } }
  default   { Write-Error "unknown target $Target" }
}
