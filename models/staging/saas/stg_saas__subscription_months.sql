select
    cast(customer_id as varchar) as customer_id,
    cast(month_start as date) as month_start,
    cast(plan_code as varchar) as plan_code,
    cast(seats as integer) as seats,
    cast(subscription_status as varchar) as subscription_status,
    cast(is_synthetic as boolean) as is_synthetic,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('saas', 'saas_subscription_months') }}
