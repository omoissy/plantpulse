select
    cast(assignments.assignment_key as varchar) as bridge_key,
    {{ dbt_utils.generate_surrogate_key(['assignments.asset_id']) }} as asset_key,
    cast(versions.customer_key as varchar) as customer_key,
    cast(assignments.asset_id as varchar) as asset_id,
    cast(assignments.customer_id as varchar) as customer_id,
    cast(assignments.start_date as date) as start_date,
    cast(assignments.end_date as date) as end_date,
    cast(assignments.start_cycle as integer) as start_cycle,
    cast(assignments.end_cycle as integer) as end_cycle,
    cast(assignments.allocation_weight as double) as allocation_weight,
    cast(assignments.is_current as boolean) as is_current,
    cast(assignments.is_synthetic as boolean) as is_synthetic
from {{ ref('int_asset_assignments') }} as assignments
inner join {{ ref('int_customer_scd') }} as versions
    on
        assignments.customer_id = versions.customer_id
        and assignments.start_date >= versions.valid_from
        and assignments.start_date < versions.valid_to
