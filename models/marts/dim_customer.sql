select
    cast(versions.customer_key as varchar) as customer_key,
    cast(versions.customer_id as varchar) as customer_id,
    cast(customers.customer_name as varchar) as customer_name,
    cast(versions.segment as varchar) as segment,
    cast(versions.region as varchar) as region,
    cast(versions.plan_code as varchar) as plan_code,
    cast(versions.customer_status as varchar) as customer_status,
    cast(versions.valid_from as date) as valid_from,
    cast(versions.valid_to as date) as valid_to,
    cast(versions.is_current as boolean) as is_current,
    cast(versions.is_synthetic as boolean) as is_synthetic
from {{ ref('int_customer_scd') }} as versions
inner join {{ ref('stg_saas__customers') }} as customers
    on versions.customer_id = customers.customer_id
