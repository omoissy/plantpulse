{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='cycle_event_key',
    on_schema_change='fail'
) }}

with events as (
    select
        {{ dbt_utils.generate_surrogate_key(['health.asset_id', 'health.cycle']) }} as cycle_event_key,
        {{ dbt_utils.generate_surrogate_key(['health.asset_id']) }} as asset_key,
        versions.customer_key,
        health.asset_id,
        assignments.customer_id,
        health.date_day,
        {{ to_date_key('health.date_day') }} as date_key,
        health.dataset,
        health.split,
        health.unit_number,
        health.cycle,
        health.setting_1,
        health.setting_2,
        health.setting_3,
        health.modeled_flight_hours as operating_hours,
        health.health_index,
        health.is_failure_cycle,
        health.source_file,
        health.ingested_at,
        health.s_01,
        health.s_02,
        health.s_03,
        health.s_04,
        health.s_05,
        health.s_06,
        health.s_07,
        health.s_08,
        health.s_09,
        health.s_10,
        health.s_11,
        health.s_12,
        health.s_13,
        health.s_14,
        health.s_15,
        health.s_16,
        health.s_17,
        health.s_18,
        health.s_19,
        health.s_20,
        health.s_21
    from {{ ref('int_cycle_health') }} as health
    inner join {{ ref('int_asset_assignments') }} as assignments
        on
            health.asset_id = assignments.asset_id
            and health.cycle >= assignments.start_cycle
            and (assignments.end_cycle is null or health.cycle <= assignments.end_cycle)
    inner join {{ ref('int_customer_scd') }} as versions
        on
            assignments.customer_id = versions.customer_id
            and health.date_day >= versions.valid_from
            and health.date_day < versions.valid_to
)

select
    cast(cycle_event_key as varchar) as cycle_event_key,
    cast(asset_key as varchar) as asset_key,
    cast(customer_key as varchar) as customer_key,
    cast(asset_id as varchar) as asset_id,
    cast(customer_id as varchar) as customer_id,
    cast(date_day as date) as date_day,
    cast(date_key as integer) as date_key,
    cast(dataset as varchar) as dataset,
    cast(split as varchar) as split,
    cast(unit_number as integer) as unit_number,
    cast(cycle as integer) as cycle,  -- noqa: RF04
    cast(setting_1 as double) as setting_1,
    cast(setting_2 as double) as setting_2,
    cast(setting_3 as double) as setting_3,
    cast(operating_hours as double) as operating_hours,
    cast(health_index as double) as health_index,
    cast(is_failure_cycle as boolean) as is_failure_cycle,
    cast(source_file as varchar) as source_file,
    cast(ingested_at as timestamp) as ingested_at,
    cast(s_01 as double) as s_01,
    cast(s_02 as double) as s_02,
    cast(s_03 as double) as s_03,
    cast(s_04 as double) as s_04,
    cast(s_05 as double) as s_05,
    cast(s_06 as double) as s_06,
    cast(s_07 as double) as s_07,
    cast(s_08 as double) as s_08,
    cast(s_09 as double) as s_09,
    cast(s_10 as double) as s_10,
    cast(s_11 as double) as s_11,
    cast(s_12 as double) as s_12,
    cast(s_13 as double) as s_13,
    cast(s_14 as double) as s_14,
    cast(s_15 as double) as s_15,
    cast(s_16 as double) as s_16,
    cast(s_17 as double) as s_17,
    cast(s_18 as double) as s_18,
    cast(s_19 as double) as s_19,
    cast(s_20 as double) as s_20,
    cast(s_21 as double) as s_21
from events
{% if is_incremental() %}
    where date_day >= (
        select {{ add_days('max(date_day)', '-' ~ var('lookback_days')) }}
        from {{ this }}
    )
{% endif %}
