# Design decisions

## Grain

`fact_cycle` is an event fact: one NASA operating cycle for one simulated engine.
`fact_asset_day` is a periodic snapshot: one row per asset per in-service day,
including the modeled repair window after a train-engine failure.
`fact_mrr_month` is a second periodic snapshot at customer-month grain.

Reliability and revenue do not share a grain. Forcing them into one fact would
either fan out MRR onto engine-days or lose the cycle. Two snapshot facts are
the Kimball move. The bridge `bridge_customer_asset` is the relationship
between them: an asset has one operator at a time and can be transferred, so
over the calendar the relationship is many to many. `allocation_weight` is 1
because a cycle is not split across customers.

## What is real

The cycle rows, the 21 sensor channels, the train/test split, and the test RUL
file are the NASA C-MAPSS zip pinned in `provenance/`. Train engines are run to
failure, so the last train cycle is an observed failure and the test RUL is a
published label. PlantPulse does not predict remaining life and does not score
a model against that label. There is no champion/challenger comparison in this
repository. Adding one would need a locked test split, a predeclared metric,
and a record of every fit. That is a different project.

## What is modeled or synthetic

These are not columns in the NASA files:

- **Calendar.** Cycle 1 of an asset maps to 2023-01-01 plus a stable offset
  from the first two hex digits of `md5(asset_id)`, modulo 120. Each later
  cycle is the next day. The offset is reproducible for a given MD5.
- **Flight hours.** `1.5 + 6.5 * clip(setting_1 / 42, 0, 1)`. Setting 1 is
  commonly read as altitude in thousands of feet. FD001 stays near 1.5 hours.
  FD002 and FD004 reach about 8. This is why utilization is about 6% on the
  single-condition subsets and about 21% on the six-condition subsets.
- **Repair length.** Two to ten days from the third hex digit of the same MD5,
  train engines only. MTTR is this number, not a shop measurement.
- **Customers, plans, seats, churn, expansion.** `plantpulse_synth` with seed
  42. Twenty-four fictional operators. Every SaaS row has `is_synthetic`.

## Uptime, MTBF, MTTR, utilization

All four are ratios of sums, not averages of ratios.

- Uptime % = uptime hours / available hours. A repair day is 0 uptime and 24
  available hours. An operating day is 24 and 24.
- Utilization = modeled flight hours / available hours.
- MTBF = train operating hours / observed failures. Test hours are excluded.
  Those engines are censored, so counting their hours would inflate MTBF.
- MTTR = synthetic repair hours / repairs. One repair per train failure, so
  MTTR is the mean modeled repair length.

## Revenue

Ending MRR = active seats × plan price, else 0.

```
ending = starting + new + expansion - contraction - churn
retained = ending - new
NRR = retained / starting
gross revenue churn = churned / starting
logo churn = churned customers / customers with starting MRR > 0
ARR = MRR × 12
```

New logos are in MRR and out of NRR. Query MRR, ARR, churn, and NRR at month
grain. Summing MRR across months double counts the same recurring revenue.
The first month of the book has no starting cohort, so NRR and churn are null
there rather than zero.

## SCD2

`dim_customer` is a type-2 dimension built from `saas_customer_history`.
`valid_to` is exclusive. The current row uses 9999-12-31. Facts store the
surrogate key that was effective on the event date.

`snap_customer` and `snap_asset` are dbt snapshots with the check strategy.
They record load-to-load change of the current extract. They are not a
substitute for the history extract: one load produces one open version.
The dimension is where the history lives. The snapshot is how the next load
closes a row when plan or status changes.

## Incremental merge

`fact_cycle` and `fact_asset_day` use `incremental_strategy: merge` on a
surrogate key, with a 7-day lookback on `date_day`. The lookback reprocesses
the latest days so a late cycle can update a snapshot that was already
written. Window features (the health baseline, the failure flag) are computed
on the full staged cycle table before the lookback filter, so the baseline
does not shrink on an incremental run. `make run` runs the merge a second
time and checks that the grain counts do not change.

## Contracts, tests, freshness

Marts have enforced contracts. Tests are generic (`not_null`, `unique`,
`relationships`, `accepted_values`, `dbt_utils.unique_combination_of_columns`,
plus `non_negative` and `valid_half_open_range`), singular (MRR identity,
SCD and assignment overlap, train failure is the terminal cycle, file pins,
synthetic flags, elementary catalog), and unit (flight hours, health index,
failure flag, MRR components).

Source freshness is the warehouse load time, `ingested_at`, warn at 24 hours
and error at 72. It is not the age of the 2008 simulation. `make run` reloads,
so a fresh clone passes. `dbt build` the next week without `make data` fails
the SLA on purpose.

## Elementary

The elementary package builds the artifact models, and its own `on-run-end`
hook uploads the run. The root project does not call that hook again. A second
call drops the per-test tables and then tries to read them.

`dim_date` has `elementary.volume_anomalies` on `date_day` with a one-day
bucket. The spine is one row per day, so a missing or extra day fails the
build. `fact_mrr_month` has `elementary.schema_changes`. A singular test also
checks that `elementary.dbt_models` lists every contracted mart. Source
freshness remains the load-time SLA.

DuckDB needs one project macro for those two tests. Elementary writes a
non-temporary monitoring table during the test and reads it from `on-run-end`.
`adapter.commit()` does nothing here, because dbt does not mark the connection
transaction as open, and the test connection's later `ROLLBACK` drops the
table. `duckdb__create_or_replace` in `macros/elementary_test_tables.sql` issues
a SQL `COMMIT` when two reads of `current_transaction_id()` return the same id
(an explicit transaction is open). When the create already autocommitted, the
id changes between those reads and `COMMIT` would raise "no transaction is
active", so the macro skips it. Dispatch searches `plantpulse` before
`elementary` so this macro is the one that runs.

## Semantic layer

MetricFlow is the only path the KPI agent uses. Dimensions are referenced
with the semantic-model prefix MetricFlow expects (`asset_day__dataset`,
`subscription_month__segment`). The agent has no SQL tool. `--demo` runs a
fixed question list against the local DuckDB semantic layer. It does not call
a hosted model and it does not need a key.

## Snowflake

`profiles.yml` has a Snowflake target that reads every credential from the
environment. Date logic that DuckDB and Snowflake spell differently goes
through `add_days`, `to_date_key`, `day_name`, and `is_weekend`. The tested
target is DuckDB. The Snowflake target is not executed in CI because this
project does not ship an account.

## Dashboard

Headline charts are the MetricFlow extracts in `dashboard/published/`.
The fleet count and the health histogram are mart aggregates and are labeled
as such. They are not a second definition of uptime or MRR.
