select
    {{ dbt_utils.generate_surrogate_key(['bounds.asset_id']) }} as asset_key,
    cast(bounds.asset_id as varchar) as asset_id,
    cast(bounds.dataset as varchar) as dataset,
    cast(bounds.split as varchar) as split,
    cast(bounds.unit_number as integer) as unit_number,
    cast(registry.n_conditions as integer) as n_conditions,
    cast(registry.n_fault_modes as integer) as n_fault_modes,
    cast(registry.fault_modes as varchar) as fault_modes,
    cast(registry.operating_conditions as varchar) as operating_conditions,
    cast(status.asset_status as varchar) as asset_status,
    cast(bounds.cycle_count as integer) as cycle_count,
    cast(bounds.first_date as date) as first_date,
    cast(bounds.last_operating_date as date) as last_operating_date,
    cast(bounds.failure_date as date) as failure_date,
    cast(bounds.repair_days as integer) as repair_days,
    cast(rul.label_rul_cycles as integer) as label_rul_cycles,
    cast(bounds.ingested_at as timestamp) as ingested_at
from {{ ref('int_asset_bounds') }} as bounds
inner join {{ ref('dataset_registry') }} as registry
    on bounds.dataset = registry.dataset
inner join {{ ref('int_asset_status') }} as status
    on bounds.asset_id = status.asset_id
left join {{ ref('stg_cmapss__rul') }} as rul
    on bounds.asset_id = rul.asset_id
