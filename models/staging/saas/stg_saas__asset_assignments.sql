select
    cast(asset_id as varchar) as asset_id,
    cast(customer_id as varchar) as customer_id,
    cast(start_cycle as integer) as start_cycle,
    cast(end_cycle as integer) as end_cycle,
    cast(allocation_weight as double) as allocation_weight,
    cast(is_synthetic as boolean) as is_synthetic,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('saas', 'saas_asset_assignments') }}
