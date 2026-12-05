select
    asset_id,
    date_day,
    health_index,
    uptime_hours,
    downtime_hours,
    available_hours
from {{ ref('fact_asset_day') }}
where (
    health_index is not null
    and (health_index < -0.500001 or health_index > 1.000001)
)
or abs((uptime_hours + downtime_hours) - available_hours) > 0.001
or available_hours <> 24
