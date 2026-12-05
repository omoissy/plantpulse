with bounds as (
    {% if target.type == 'snowflake' %}
    select
        dateadd(day, row_number() over (order by seq4()) - 1, cast('2022-01-01' as date)) as date_day
    from table(generator(rowcount => 1826))
    {% else %}
        select cast(gs as date) as date_day
        from generate_series(date '2022-01-01', date '2026-12-31', interval 1 day) as spine (gs)
    {% endif %}
)

select
    date_day,
    {{ to_date_key('date_day') }} as date_key,
    cast(extract(year from date_day) as integer) as year_number,
    cast(extract(quarter from date_day) as integer) as quarter_number,
    cast(extract(month from date_day) as integer) as month_number,
    cast(date_trunc('month', date_day) as date) as month_start,
    {{ day_name('date_day') }} as day_name,
    {{ is_weekend('date_day') }} as is_weekend
from bounds
