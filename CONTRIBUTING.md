# Contributing

`make run` is the check that matters: it loads the pinned NASA zip, regenerates
the synthetic SaaS extract, and runs `dbt build`, source freshness, MetricFlow,
and the Python tests.

## Data rules

- Do not commit `data/raw/`, the DuckDB file, or `target/`.
- If the NASA zip changes, update `provenance/cmapss.sha256`,
  `provenance/cmapss_files.sha256`, `seeds/expected_cmapss_files.csv`, and
  `seeds/expected_source_pin.csv` in the same change. The Python pin test
  keeps those files aligned.
- Customer, subscription, revenue, repair duration, and calendar dates are
  synthetic or modeled. New columns of that kind stay on `is_synthetic` or
  say so in the model description.
- Do not score a predictive model against the NASA RUL labels in this
  repository. Those labels are stored as labels.

## Metrics

Change the measure in `models/marts/_metrics.yml` and the matching sentence in
the README together. `make ci` fails if the published extracts are stale
(`extracts-check`) or if the README disagrees with them
(`tests/python/test_readme_numbers.py`). Query the metric with `mf query`. Do not add a second
definition in the dashboard.

## Warehouses

DuckDB is the default and the tested target. Snowflake is `--target snowflake`
and reads credentials from the environment. Do not put a password in
`profiles.yml`.
