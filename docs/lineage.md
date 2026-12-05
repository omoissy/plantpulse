# Model lineage

The picture is the dbt docs lineage graph for `fact_asset_day`,
captured from a local `dbt docs serve` by `scripts/capture_screenshots.py`.

![dbt docs lineage for fact_asset_day](figures/lineage.png)

The mermaid graph is the same project, written from `target/manifest.json`
by this script. Elementary and package nodes are omitted.

```mermaid
flowchart LR
    bridge_customer_asset[bridge_customer_asset]:::marts
    dataset_registry[dataset_registry]:::seed
    dim_asset[dim_asset]:::marts
    dim_customer[dim_customer]:::marts
    dim_date[dim_date]:::marts
    expected_cmapss_files[expected_cmapss_files]:::seed
    expected_source_pin[expected_source_pin]:::seed
    fact_asset_day[fact_asset_day]:::marts
    fact_cycle[fact_cycle]:::marts
    fact_mrr_month[fact_mrr_month]:::marts
    int_asset_assignments[int_asset_assignments]:::intermediate
    int_asset_bounds[int_asset_bounds]:::intermediate
    int_asset_status[int_asset_status]:::intermediate
    int_customer_scd[int_customer_scd]:::intermediate
    int_cycle_health[int_cycle_health]:::intermediate
    int_date_spine[int_date_spine]:::intermediate
    int_mrr_components[int_mrr_components]:::intermediate
    snap_asset[snap_asset]:::snapshots
    snap_customer[snap_customer]:::snapshots
    stg_cmapss__cycles[stg_cmapss__cycles]:::staging
    stg_cmapss__files[stg_cmapss__files]:::staging
    stg_cmapss__rul[stg_cmapss__rul]:::staging
    stg_saas__asset_assignments[stg_saas__asset_assignments]:::staging
    stg_saas__customer_history[stg_saas__customer_history]:::staging
    stg_saas__customers[stg_saas__customers]:::staging
    stg_saas__pipeline_run[stg_saas__pipeline_run]:::staging
    stg_saas__plans[stg_saas__plans]:::staging
    stg_saas__subscription_months[stg_saas__subscription_months]:::staging
    int_asset_bounds --> dim_asset
    dataset_registry --> dim_asset
    int_asset_status --> dim_asset
    stg_cmapss__rul --> dim_asset
    int_customer_scd --> dim_customer
    stg_saas__customers --> dim_customer
    int_asset_assignments --> bridge_customer_asset
    int_customer_scd --> bridge_customer_asset
    int_date_spine --> dim_date
    int_asset_bounds --> fact_asset_day
    int_date_spine --> fact_asset_day
    int_asset_assignments --> fact_asset_day
    int_customer_scd --> fact_asset_day
    int_cycle_health --> fact_asset_day
    int_mrr_components --> fact_mrr_month
    int_customer_scd --> fact_mrr_month
    int_cycle_health --> fact_cycle
    int_asset_assignments --> fact_cycle
    int_customer_scd --> fact_cycle
    stg_saas__asset_assignments --> int_asset_assignments
    int_cycle_health --> int_asset_bounds
    stg_saas__subscription_months --> int_mrr_components
    stg_saas__plans --> int_mrr_components
    int_asset_bounds --> int_asset_status
    stg_cmapss__cycles --> int_cycle_health
    stg_saas__customer_history --> int_customer_scd
    stg_saas__customers --> snap_customer
    int_asset_status --> snap_asset
    classDef staging fill:#d6eaf8,stroke:#1a5276
    classDef intermediate fill:#fcf3cf,stroke:#7d6608
    classDef marts fill:#d5f5e3,stroke:#0e6655
    classDef snapshots fill:#f5cba7,stroke:#6e2c00
    classDef seed fill:#e8daef,stroke:#4a235a
    classDef other fill:#f4f6f7,stroke:#566573
```
