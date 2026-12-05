select
    dataset,
    split,
    count(*) as cycle_rows,
    count(distinct asset_id) as assets
from {{ ref('fact_cycle') }}
group by dataset, split
