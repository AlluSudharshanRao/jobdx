# On Windows without make, use the same targets through PowerShell: .\make.ps1 <target>
UV ?= uv
CASES ?= all
CONFIG ?= configs/eval/default.yaml
REPEATS ?= 3

.PHONY: install env check lint types test cases eval smoke rehearse up down demo load replay logs
install:            ; $(UV) sync
env:                ; $(UV) run python scripts/make_env.py
check: lint types test
lint:               ; $(UV) run ruff check . && $(UV) run ruff format --check .
types:              ; $(UV) run mypy
test:               ; $(UV) run pytest -n 4 --cov --cov-fail-under=80
cases:              ; $(UV) run python -m bench.build_cases
eval:               ; $(UV) run clustermedic eval --cases $(CASES) --eval-config $(CONFIG) --repeats $(REPEATS)
smoke:              ; $(UV) run clustermedic eval --cases smoke --repeats 1 --out var/smoke --baseline bench/baseline.json
rehearse:           ; $(UV) run bash scripts/rehearse_slurm.sh
up: env             ; docker compose up -d --build --wait
down:               ; docker compose down
demo: up            ; $(UV) run python scripts/demo.py
load:               ; $(UV) run python tests/load/load_test.py
replay:             ; docker compose run --rm worker replay $(INCIDENT)
logs:               ; docker compose logs -f api worker executor
