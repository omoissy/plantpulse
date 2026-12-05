select asset_id
from {{ ref('fact_cycle') }}
where split = 'train'
group by asset_id
having
    sum(case when is_failure_cycle then 1 else 0 end) <> 1
    or max(case when is_failure_cycle then cycle end) <> max(cycle)

union all

select asset_id
from {{ ref('fact_cycle') }}
where
    split = 'test'
    and is_failure_cycle
