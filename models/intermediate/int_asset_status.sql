select
    asset_id,
    dataset,
    split,
    case
        when split = 'train' then 'repaired'
        else 'in_service'
    end as asset_status,
    cycle_count
from {{ ref('int_asset_bounds') }}
