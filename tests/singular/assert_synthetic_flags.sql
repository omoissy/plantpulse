select
    'fact_mrr_month' as model_name,
    customer_id as entity_id
from {{ ref('fact_mrr_month') }}
where is_synthetic <> true

union all

select
    'bridge_customer_asset' as model_name,
    asset_id as entity_id
from {{ ref('bridge_customer_asset') }}
where is_synthetic <> true

union all

select
    'dim_customer' as model_name,
    customer_id as entity_id
from {{ ref('dim_customer') }}
where is_synthetic <> true
