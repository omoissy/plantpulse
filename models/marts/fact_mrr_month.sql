select
    {{ dbt_utils.generate_surrogate_key(['components.customer_id', 'components.month_start']) }} as mrr_month_key,
    cast(versions.customer_key as varchar) as customer_key,
    cast(components.customer_id as varchar) as customer_id,
    cast(components.month_start as date) as month_start,
    {{ to_date_key('components.month_start') }} as date_key,
    cast(components.plan_code as varchar) as plan_code,
    cast(versions.segment as varchar) as segment,
    cast(versions.region as varchar) as region,
    cast(components.seats as integer) as seats,
    cast(components.subscription_status as varchar) as subscription_status,
    cast(components.price_usd_per_asset_month as double) as price_usd_per_asset_month,
    cast(components.ending_mrr as double) as ending_mrr,
    cast(components.starting_mrr as double) as starting_mrr,
    cast(components.new_mrr as double) as new_mrr,
    cast(components.expansion_mrr as double) as expansion_mrr,
    cast(components.contraction_mrr as double) as contraction_mrr,
    cast(components.churned_mrr as double) as churned_mrr,
    cast(components.retained_mrr as double) as retained_mrr,
    cast(components.starting_customer as integer) as starting_customer,
    cast(components.churned_customer as integer) as churned_customer,
    cast(components.is_synthetic as boolean) as is_synthetic
from {{ ref('int_mrr_components') }} as components
inner join {{ ref('int_customer_scd') }} as versions
    on
        components.customer_id = versions.customer_id
        and components.month_start >= versions.valid_from
        and components.month_start < versions.valid_to
