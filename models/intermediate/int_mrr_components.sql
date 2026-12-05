with priced as (
    select
        months.customer_id,
        months.month_start,
        months.plan_code,
        months.seats,
        months.subscription_status,
        months.is_synthetic,
        plan_catalog.price_usd_per_asset_month,
        case
            when months.subscription_status = 'active'
                then cast(months.seats as double) * plan_catalog.price_usd_per_asset_month
            else 0.0
        end as ending_mrr
    from {{ ref('stg_saas__subscription_months') }} as months
    inner join {{ ref('stg_saas__plans') }} as plan_catalog
        on months.plan_code = plan_catalog.plan_code
),

lagged as (
    select
        priced.customer_id,
        priced.month_start,
        priced.plan_code,
        priced.seats,
        priced.subscription_status,
        priced.is_synthetic,
        priced.price_usd_per_asset_month,
        priced.ending_mrr,
        coalesce(
            lag(priced.ending_mrr) over (
                partition by priced.customer_id
                order by priced.month_start
            ),
            0.0
        ) as starting_mrr
    from priced
)

select
    customer_id,
    month_start,
    plan_code,
    seats,
    subscription_status,
    is_synthetic,
    price_usd_per_asset_month,
    ending_mrr,
    starting_mrr,
    case
        when starting_mrr = 0 and ending_mrr > 0 then ending_mrr
        else 0.0
    end as new_mrr,
    case
        when starting_mrr > 0 and ending_mrr > starting_mrr then ending_mrr - starting_mrr
        else 0.0
    end as expansion_mrr,
    case
        when starting_mrr > 0 and ending_mrr > 0 and ending_mrr < starting_mrr then starting_mrr - ending_mrr
        else 0.0
    end as contraction_mrr,
    case
        when starting_mrr > 0 and ending_mrr = 0 then starting_mrr
        else 0.0
    end as churned_mrr,
    case
        when starting_mrr = 0 and ending_mrr > 0 then 0.0
        else ending_mrr
    end as retained_mrr,
    case when starting_mrr > 0 then 1 else 0 end as starting_customer,
    case when starting_mrr > 0 and ending_mrr = 0 then 1 else 0 end as churned_customer
from lagged
