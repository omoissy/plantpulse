-- Elementary's artifact model must list every contracted mart.
select required_models.model_name
from (
    select 'dim_date' as model_name
    union all
    select 'dim_asset'
    union all
    select 'dim_customer'
    union all
    select 'bridge_customer_asset'
    union all
    select 'fact_cycle'
    union all
    select 'fact_asset_day'
    union all
    select 'fact_mrr_month'
) as required_models
left join {{ ref('elementary', 'dbt_models') }} as tracked
    on required_models.model_name = tracked.name
where tracked.name is null
