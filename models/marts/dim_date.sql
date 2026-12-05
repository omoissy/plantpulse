select
    cast(date_day as date) as date_day,
    cast(date_key as integer) as date_key,
    cast(year_number as integer) as year_number,
    cast(quarter_number as integer) as quarter_number,
    cast(month_number as integer) as month_number,
    cast(month_start as date) as month_start,
    cast(day_name as varchar) as day_name,
    cast(is_weekend as boolean) as is_weekend
from {{ ref('int_date_spine') }}
