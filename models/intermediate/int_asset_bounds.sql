select
    asset_id,
    any_value(dataset) as dataset,
    any_value(split) as split,
    any_value(unit_number) as unit_number,
    min(date_day) as first_date,
    max(date_day) as last_operating_date,
    max(case when is_failure_cycle then date_day end) as failure_date,
    max(cycle) as cycle_count,
    max(repair_days) as repair_days,
    max(ingested_at) as ingested_at
from {{ ref('int_cycle_health') }}
group by asset_id
