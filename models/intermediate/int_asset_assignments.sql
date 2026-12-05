select
    {{ dbt_utils.generate_surrogate_key(['asset_id', 'customer_id', 'start_cycle']) }} as assignment_key,
    asset_id,
    customer_id,
    start_cycle,
    end_cycle,
    {{ cycle_date('asset_id', 'start_cycle') }} as start_date,
    case
        when end_cycle is null then cast('{{ var("open_ended_date") }}' as date)
        else {{ add_days(cycle_date('asset_id', 'end_cycle'), '1') }}
    end as end_date,
    cast(allocation_weight as double) as allocation_weight,
    end_cycle is null as is_current,
    is_synthetic
from {{ ref('stg_saas__asset_assignments') }}
