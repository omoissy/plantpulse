select
    left_assignment.asset_id,
    left_assignment.bridge_key,
    right_assignment.bridge_key as other_key
from {{ ref('bridge_customer_asset') }} as left_assignment
inner join {{ ref('bridge_customer_asset') }} as right_assignment
    on
        left_assignment.asset_id = right_assignment.asset_id
        and left_assignment.bridge_key < right_assignment.bridge_key
        and left_assignment.start_date < right_assignment.end_date
        and left_assignment.end_date > right_assignment.start_date
