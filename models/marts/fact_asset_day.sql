{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='asset_day_key',
    on_schema_change='fail'
) }}

with spine as (
    select
        bounds.asset_id,
        bounds.dataset,
        bounds.split,
        bounds.last_operating_date,
        bounds.repair_days,
        bounds.ingested_at,
        dates.date_day
    from {{ ref('int_asset_bounds') }} as bounds
    inner join {{ ref('int_date_spine') }} as dates
        on
            dates.date_day between bounds.first_date
            and {{ add_days('bounds.last_operating_date', 'bounds.repair_days') }}
),

assembled as (
    select
        {{ dbt_utils.generate_surrogate_key(['spine.asset_id', 'spine.date_day']) }} as asset_day_key,
        {{ dbt_utils.generate_surrogate_key(['spine.asset_id']) }} as asset_key,
        versions.customer_key,
        spine.asset_id,
        assignments.customer_id,
        spine.date_day,
        {{ to_date_key('spine.date_day') }} as date_key,
        spine.dataset,
        spine.split,
        versions.segment,
        case
            when health.cycle is not null then health.modeled_flight_hours
            else 0.0
        end as operating_hours,
        cast({{ var('available_hours_per_day') }} as double) as available_hours,
        case
            when spine.date_day > spine.last_operating_date
                then cast({{ var('available_hours_per_day') }} as double)
            else 0.0
        end as downtime_hours,
        case
            when health.is_failure_cycle then 1
            else 0
        end as failure_count,
        case
            when
                spine.date_day = {{ add_days('spine.last_operating_date', '1') }}
                and spine.repair_days > 0 then 1
            else 0
        end as repair_count,
        case
            when spine.date_day > spine.last_operating_date
                then cast({{ var('available_hours_per_day') }} as double)
            else 0.0
        end as repair_hours,
        case
            when spine.split = 'train' and health.cycle is not null then health.modeled_flight_hours
            else 0.0
        end as mtbf_operating_hours,
        health.health_index,
        spine.date_day > spine.last_operating_date as is_in_repair,
        spine.ingested_at
    from spine
    inner join {{ ref('int_asset_assignments') }} as assignments
        on
            spine.asset_id = assignments.asset_id
            and spine.date_day >= assignments.start_date
            and spine.date_day < assignments.end_date
    inner join {{ ref('int_customer_scd') }} as versions
        on
            assignments.customer_id = versions.customer_id
            and spine.date_day >= versions.valid_from
            and spine.date_day < versions.valid_to
    left join {{ ref('int_cycle_health') }} as health
        on
            spine.asset_id = health.asset_id
            and spine.date_day = health.date_day
)

select
    cast(asset_day_key as varchar) as asset_day_key,
    cast(asset_key as varchar) as asset_key,
    cast(customer_key as varchar) as customer_key,
    cast(asset_id as varchar) as asset_id,
    cast(customer_id as varchar) as customer_id,
    cast(date_day as date) as date_day,
    cast(date_key as integer) as date_key,
    cast(dataset as varchar) as dataset,
    cast(split as varchar) as split,
    cast(segment as varchar) as segment,
    cast(operating_hours as double) as operating_hours,
    cast(available_hours as double) as available_hours,
    cast(downtime_hours as double) as downtime_hours,
    cast(available_hours - downtime_hours as double) as uptime_hours,
    cast(failure_count as integer) as failure_count,
    cast(repair_count as integer) as repair_count,
    cast(repair_hours as double) as repair_hours,
    cast(mtbf_operating_hours as double) as mtbf_operating_hours,
    cast(health_index as double) as health_index,
    cast(is_in_repair as boolean) as is_in_repair,
    cast(ingested_at as timestamp) as ingested_at
from assembled
{% if is_incremental() %}
    where date_day >= (
        select {{ add_days('max(date_day)', '-' ~ var('lookback_days')) }}
        from {{ this }}
    )
{% endif %}
