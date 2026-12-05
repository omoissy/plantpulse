# Model lineage

Generated from `target/manifest.json` by `scripts/lineage_mermaid.py`.
Elementary and package nodes are omitted.

<!-- TODO: replace this diagram with a screenshot of the dbt docs DAG.
Run `dbt docs generate && dbt docs serve`, open a mart, and capture the lineage view.
The diagram below is the graph from the manifest, not a screenshot. -->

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
    int_mrr_components --> fact_mrr_month
    int_customer_scd --> fact_mrr_month
    int_cycle_health --> int_asset_bounds
    stg_saas__asset_assignments --> int_asset_assignments
    stg_cmapss__cycles --> int_cycle_health
    int_customer_scd --> dim_customer
    stg_saas__customers --> dim_customer
    int_asset_assignments --> bridge_customer_asset
    int_customer_scd --> bridge_customer_asset
    int_asset_bounds --> fact_asset_day
    int_date_spine --> fact_asset_day
    int_asset_assignments --> fact_asset_day
    int_customer_scd --> fact_asset_day
    int_cycle_health --> fact_asset_day
    int_cycle_health --> fact_cycle
    int_asset_assignments --> fact_cycle
    int_customer_scd --> fact_cycle
    int_asset_bounds --> int_asset_status
    stg_saas__subscription_months --> int_mrr_components
    stg_saas__plans --> int_mrr_components
    int_date_spine --> dim_date
    int_asset_bounds --> dim_asset
    dataset_registry --> dim_asset
    int_asset_status --> dim_asset
    stg_cmapss__rul --> dim_asset
    stg_saas__customer_history --> int_customer_scd
    int_asset_status --> snap_asset
    stg_saas__customers --> snap_customer
    classDef staging fill:#d6eaf8,stroke:#1a5276
    classDef intermediate fill:#fcf3cf,stroke:#7d6608
    classDef marts fill:#d5f5e3,stroke:#0e6655
    classDef snapshots fill:#f5cba7,stroke:#6e2c00
    classDef seed fill:#e8daef,stroke:#4a235a
    classDef other fill:#f4f6f7,stroke:#566573
```
