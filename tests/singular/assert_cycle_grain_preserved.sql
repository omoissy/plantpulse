with staged as (
    select count(*) as row_count
    from {{ ref('stg_cmapss__cycles') }}
),

facts as (
    select count(*) as row_count
    from {{ ref('fact_cycle') }}
)

select
    staged.row_count as staged_rows,
    facts.row_count as fact_rows
from staged
cross join facts
where staged.row_count <> facts.row_count
