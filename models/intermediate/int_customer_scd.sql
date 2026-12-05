select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'valid_from']) }} as customer_key,
    customer_id,
    valid_from,
    coalesce(valid_to, cast('{{ var("open_ended_date") }}' as date)) as valid_to,
    valid_to is null as is_current,
    plan_code,
    customer_status,
    segment,
    region,
    is_synthetic
from {{ ref('stg_saas__customer_history') }}
