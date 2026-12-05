select
    left_version.customer_id,
    left_version.customer_key,
    right_version.customer_key as other_key
from {{ ref('dim_customer') }} as left_version
inner join {{ ref('dim_customer') }} as right_version
    on
        left_version.customer_id = right_version.customer_id
        and left_version.customer_key < right_version.customer_key
        and left_version.valid_from < right_version.valid_to
        and left_version.valid_to > right_version.valid_from
