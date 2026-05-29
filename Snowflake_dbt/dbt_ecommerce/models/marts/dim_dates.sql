with date_spine as (
    select dateadd(day, seq4(), '2016-01-01'::date) as date_key
    from table(generator(rowcount => 3653))
)

select
    date_key,
    day(date_key) as day,
    month(date_key) as month,
    year(date_key) as year,
    quarter(date_key) as quarter,
    dayofweek(date_key) as day_of_week,
    dayname(date_key) as day_name,
    monthname(date_key) as month_name,
    dayofweek(date_key) in (0, 6) as is_weekend
from date_spine
where date_key <= '2025-12-31'::date
