# PlantPulse

[![ci](https://github.com/omoissy/plantpulse/actions/workflows/ci.yml/badge.svg)](https://github.com/omoissy/plantpulse/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)

A dbt Core project that turns 265,256 NASA turbofan engine cycles and a synthetic subscription book into a tested star schema and governed MetricFlow KPIs.

**Headline result:** one command builds it all from a clean clone and MetricFlow reports 98.55% fleet uptime, MTBF from 309 h (FD001) to 1,283 h (FD004), and $957,480 ARR for 2025-12 on the synthetic book ([Metrics](#metrics)).

> **Limits:** every verified run uses DuckDB. The Snowflake target is configured but has never been executed against an account. Customers, plans, seats, churn and repair hours are synthetic.

![PlantPulse Streamlit dashboard: uptime, MTBF and MRR tiles from MetricFlow](docs/figures/dashboard.png)

**Quickstart** (Python 3.12, Make; the first run downloads the 12 MB NASA zip):

```bash
make run
```

PlantPulse is a dbt Core project for a fictional predictive-maintenance
subscription sold to operators of turbofan fleets. Engine cycles are the NASA
C-MAPSS degradation data. Customers, plans, seats, churn, and repair duration
are synthetic and labeled that way.

One command on a clean clone installs dependencies, checks the NASA zip,
loads DuckDB, and runs `dbt build` with the tests, the docs, and a MetricFlow
query for every headline metric.

```bash
make run
```

DuckDB is the default. Snowflake is a second target and is not required.

## Architecture

```mermaid
flowchart LR
  nasa["NASA C-MAPSS zip"] --> raw["DuckDB raw"]
  synth["Synthetic SaaS, seed 42"] --> raw
  raw --> stg["staging views"]
  stg --> mid["intermediate"]
  mid --> marts["marts: star schema"]
  marts --> mf["MetricFlow"]
  mf --> agent["KPI agent"]
  mf --> dash["Streamlit"]
  marts --> dash
  marts --> docs["dbt docs"]
```

| Layer | What it holds |
| --- | --- |
| `raw` | Cycles, RUL labels, file digests, and the synthetic SaaS extract |
| staging | Casts and names. No joins |
| intermediate | Health index, calendar, SCD versions, MRR components, assignment dates |
| marts | `dim_asset`, `dim_customer`, `dim_date`, `fact_cycle`, `fact_asset_day`, `fact_mrr_month`, `bridge_customer_asset` |
| snapshots | `snap_customer`, `snap_asset` |

`fact_cycle` is an event fact, one row per engine cycle. `fact_asset_day` and
`fact_mrr_month` are periodic snapshots. The bridge is the customer-to-asset
assignment over time. The longer argument is in [docs/decisions.md](docs/decisions.md).

## Run it

Requirements: Python 3.12, Make, and network access for the first download
and for `dbt deps`.

```bash
make run          # install, load, dbt build, freshness, docs, MetricFlow, figures, tests
make dashboard    # Streamlit on http://127.0.0.1:8741
python -m kpi_agent "What is MTBF by dataset?"
python -m kpi_agent --demo
```

`make run` creates `.venv`. dbt uses `profiles.yml` in the repo
(`DBT_PROFILES_DIR` is set by the Makefile). The warehouse file is
`data/warehouse/plantpulse.duckdb` and is not committed.

Useful pieces:

| Target | What it does |
| --- | --- |
| `make data` | Download, verify, generate SaaS, load raw |
| `make build` | `dbt build` |
| `make freshness` | Source freshness SLA |
| `make metrics` | MetricFlow query for every headline metric |
| `make lint` | sqlfluff |
| `make docs` | `dbt docs generate` and the mermaid lineage diagram |

## Data

The telemetry is the Turbofan Engine Degradation Simulation Data Set from the
NASA Ames Prognostics Center of Excellence.

- Catalog: <https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data>
- Primary zip: <https://data.nasa.gov/docs/legacy/CMAPSSData.zip>
- Fallback mirror: <https://zenodo.org/records/15346912> (DOI 10.5281/zenodo.15346912)

Pinned digest of that zip:

```
sha256  74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f
md5     79a22f36e80606c69d0e9e4da5bb2b7a
```

The loader refuses a zip or a text member that does not match
`provenance/`. `dbt build` checks the loaded hashes against
`seeds/expected_cmapss_files.csv`. Citation, the column layout, the FD004
readme mismatch, and the license note are in [provenance/SOURCE.md](provenance/SOURCE.md).
Sensor names are in [docs/sensors.md](docs/sensors.md).

The NASA portal record is public and does not name an SPDX license. NASA is a
US government agency. This repository does not claim copyright in the dataset
and does not commit the zip. Project code is MIT, copyright omoissy.

The pinned zip has 265,256 cycle rows and 1,416 engines (709 train, 707 test).
The readme inside the zip swaps the FD004 train and test counts relative to
the files. The files win.

Synthetic SaaS data is generated with seed 42: 24 fictional operators, three
plans (Monitor $45, Predict $140, Autopilot $320 per asset-month), and a
scripted mix of new logos, expansion, contraction, and six churns. It is not
a scrape of a real vendor.

## Metrics

Definitions live in `models/marts/_metrics.yml`. The numbers below are from
MetricFlow on the pinned zip and seed 42. They are ratios of sums.

| Metric | Definition | This build |
| --- | --- | --- |
| Uptime % | Uptime hours / available hours. Repair days are down. | 98.55% overall |
| Utilization | Modeled flight hours / available hours | 6.2% on FD001, 21.4% on FD002, 6.2% on FD003, 21.5% on FD004 |
| MTBF | Train operating hours / observed failures. Test engines are censored and excluded. | FD001 309 h, FD002 1,078 h, FD003 371 h, FD004 1,283 h |
| MTTR | Synthetic repair hours / repairs | 132 h overall |
| MRR | Sum of ending MRR for one month. Do not sum across months. | $79,790 in 2025-12 |
| ARR | MRR × 12 for that same month | $957,480 in 2025-12 |
| Gross revenue churn | Churned MRR / starting MRR | Nonzero in the months a logo churns, for example 6.4% in 2024-02 |
| Logo churn | Churned customers / customers with starting MRR | About 4% to 9% in those same months |
| Net revenue retention | (Ending MRR − new MRR) / starting MRR | 109.8% in 2023-10, 94.9% in 2024-02, 100% once the book is stable |

![Uptime and utilization by C-MAPSS subset](docs/figures/uptime_utilization.png)

![Synthetic month-end MRR](docs/figures/mrr.png)

![Net revenue retention](docs/figures/nrr.png)

The NRR axis runs from 80% to 120% so a ten-point move is visible. The dashed
line is 100%. It is not a zero-based axis.

## Lineage

`make docs` writes `target/index.html` (`dbt docs generate`) and the mermaid
graph in [docs/lineage.md](docs/lineage.md). The picture is the dbt docs
lineage graph for `fact_asset_day`, captured from a local docs server.
Elementary and package nodes are left out of the mermaid graph.

![dbt docs lineage for fact_asset_day](docs/figures/lineage.png)

## KPI agent

The agent answers only by calling MetricFlow. It has no SQL path. `--demo`
runs nine KPI questions and one refusal against the local warehouse. It does
not call a hosted model and it does not need an API key.

```bash
python -m kpi_agent --demo
python -m kpi_agent.mcp_server   # stdio MCP, tool name ask_kpi
```

Group-by names are the ones MetricFlow publishes, such as
`asset_day__dataset` and `metric_time__month`. Asking for MRR by dataset is
rejected because that dimension is not on the revenue semantic model.

## Dashboard

`make dashboard` serves Streamlit at <http://127.0.0.1:8741>. Metric charts
read `dashboard/published/`, which `make run` fills from MetricFlow. The fleet
count and the health histogram read marts and are labeled as mart aggregates.
The health index is an engineered feature, not a remaining-life prediction.

![PlantPulse dashboard](docs/figures/dashboard.png)

To put the same app on Streamlit Community Cloud, point the app at
`dashboard/app.py` and the requirements file at `requirements.txt` (Python
3.12, see `runtime.txt`). Do not add secrets. The published CSVs are in git,
so the Cloud app can render without a warehouse. Rebuild them locally with
`make metrics publish figures` after a model change. This repository does not
deploy the app.

## CI

`.github/workflows/ci.yml` on pull requests and on `main` installs the pinned
requirements and runs `make ci`, the same steps you can run locally:

1. Load data and verify the NASA digest (`data`), then `dbt deps`.
2. sqlfluff on the SQL and ruff on the Python (`lint`).
3. Python tests (`pytest`).
4. A full `dbt build` on the local DuckDB warehouse. State deferral was
   removed because the CI warehouse is rebuilt from scratch on every run, so
   deferred production tables never exist there.
5. Re-run the incremental models and require the same grain counts
   (`incremental-check`).
6. Source freshness, then every headline metric through MetricFlow
   (`metrics`).
7. Publish the dashboard extracts and fail if they differ from the committed
   `dashboard/published/` (`publish`, `extracts-check`). A Python test checks
   the numbers in this README against those extracts.
8. The KPI agent's demo questions (`agent-demo`).

`.github/workflows/secret-scan.yml` runs gitleaks on every push and pull
request. Workflow actions are pinned to commit SHAs, and Dependabot checks the
pip requirements and the actions weekly.

## Warehouses

DuckDB, target `dev`, file `data/warehouse/plantpulse.duckdb`.

Snowflake, target `snowflake`. Set `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`,
`SNOWFLAKE_PASSWORD`, `SNOWFLAKE_ROLE`, `SNOWFLAKE_DATABASE`,
`SNOWFLAKE_WAREHOUSE`, and optionally `SNOWFLAKE_SCHEMA`. Then:

```bash
dbt build --target snowflake
```

Nothing in `profiles.yml` is a secret. CI does not run the Snowflake target.

### Run on MotherDuck (free tier)

MotherDuck is hosted DuckDB, target `motherduck`, database `md:plantpulse`.
Local DuckDB stays the default, so `make run` needs no account. Create a
MotherDuck access token and export it, then:

```bash
export MOTHERDUCK_TOKEN=...   # read from the environment, never committed
make run-md
```

`make run-md` runs `make data` locally, creates the `plantpulse` database in
MotherDuck if it does not exist (`CREATE DATABASE IF NOT EXISTS plantpulse`),
copies the `raw` schema there, then runs `dbt build --target motherduck`,
source freshness, and the MetricFlow queries against it.

With `MOTHERDUCK_TOKEN` set, the KPI agent (`python -m kpi_agent --demo`) runs
its MetricFlow queries on the `motherduck` target, and `make dashboard` reads
the metrics through MetricFlow on that target and the fleet and health charts
from the MotherDuck marts with SELECT statements. Set
`PLANTPULSE_WAREHOUSE=local` to keep them on local DuckDB or the published
extracts while the token is set. `make run` always stays local.

CI on pull requests and pushes stays on local DuckDB and needs no secret. A
manual `workflow_dispatch` run adds a MotherDuck job that is skipped unless the
`MOTHERDUCK_TOKEN` repository secret exists.

## Layout

```
profiles.yml, dbt_project.yml, packages.yml
models/staging, models/intermediate, models/marts
snapshots, seeds, macros, tests
plantpulse_data, plantpulse_synth, plantpulse_metrics
scripts, kpi_agent, dashboard
provenance, docs
.github/workflows/ci.yml
```

## Design decisions, short version

- Two snapshot facts, because uptime and MRR are different grains.
- Test engines stay out of MTBF. Their failure time was not observed.
- Repair hours, flight hours, and the calendar are modeled. The README and the
  column descriptions say so. SaaS rows carry `is_synthetic`.
- Customer history is an SCD2 dimension. dbt snapshots track load-to-load
  change of the current extract and do not invent history the source did not send.
- Incremental models merge on a surrogate key and reprocess seven days.
- The KPI agent is not allowed to write SQL. Charts of metrics are MetricFlow
  output, not a second query with the same name.

Detail, including how Elementary commits its monitoring tables on DuckDB, is in
[docs/decisions.md](docs/decisions.md).

## Known gaps

- Snowflake is configured and the date macros branch on `target.type`. It has
  not been executed against an account.
- There is no remaining-life model. The test RUL file is stored as a label.
