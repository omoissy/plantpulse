select
    cast(plan_code as varchar) as plan_code,
    cast(plan_name as varchar) as plan_name,
    cast(price_usd_per_asset_month as double) as price_usd_per_asset_month,
    cast(is_synthetic as boolean) as is_synthetic,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('saas', 'saas_plans') }}
