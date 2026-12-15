.PHONY: run run-md load-md install data deps build incremental-check freshness docs metrics publish figures lint pytest agent-demo dashboard

VENV := .venv
PY := $(VENV)/bin/python
DBT := $(VENV)/bin/dbt
export DBT_PROFILES_DIR := $(CURDIR)
export DBT_SEND_ANONYMOUS_USAGE_STATS := false
export DO_NOT_TRACK := 1

# The local pipeline always reads the local warehouse, even if MOTHERDUCK_TOKEN is set.
run: export PLANTPULSE_WAREHOUSE := local
run: install data deps build incremental-check freshness docs metrics publish figures pytest agent-demo
	@echo "PlantPulse is built. Dashboard: make dashboard"

# MotherDuck (hosted DuckDB). Needs MOTHERDUCK_TOKEN in the environment.
# Loads the raw schema into the MotherDuck database plantpulse, then builds and
# queries it with the motherduck target. The local warehouse stays the default.
run-md:
	@test -n "$$MOTHERDUCK_TOKEN" || { echo "Set MOTHERDUCK_TOKEN to run against MotherDuck."; exit 1; }
	$(MAKE) install data deps load-md
	$(DBT) build --target motherduck
	$(DBT) source freshness --target motherduck
	$(PY) scripts/query_metrics.py
	$(PY) scripts/publish_extracts.py
	@echo "PlantPulse is built on MotherDuck. Dashboard: MOTHERDUCK_TOKEN=... make dashboard"

load-md:
	$(PY) scripts/load_motherduck.py

install:
	python3 -m venv $(VENV)
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt

data:
	$(PY) scripts/prepare_data.py

deps:
	$(DBT) deps

build:
	$(DBT) build

incremental-check:
	$(PY) scripts/check_incremental.py

freshness:
	$(DBT) source freshness

docs:
	$(DBT) docs generate
	$(PY) scripts/lineage_mermaid.py

metrics:
	$(PY) scripts/query_metrics.py

publish:
	$(PY) scripts/publish_extracts.py

figures:
	$(PY) scripts/make_figures.py

lint:
	$(VENV)/bin/sqlfluff lint models macros snapshots tests analyses
	$(VENV)/bin/ruff check .

pytest:
	$(PY) -m pytest tests/python -q

agent-demo:
	$(PY) -m kpi_agent --demo

dashboard:
	$(VENV)/bin/streamlit run dashboard/app.py --server.port 8741 --server.headless true
