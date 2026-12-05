select
    cast(customer_id as varchar) as customer_id,
    cast(valid_from as date) as valid_from,
    cast(valid_to as date) as valid_to,
    cast(plan_code as varchar) as plan_code,
    cast(customer_status as varchar) as customer_status,
    cast(segment as varchar) as segment,
    cast(region as varchar) as region,
    cast(is_synthetic as boolean) as is_synthetic,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('saas', 'saas_customer_history') }}
