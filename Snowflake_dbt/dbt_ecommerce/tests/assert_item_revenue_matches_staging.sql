-- Fails if fact revenue differs from staging revenue (catches fan-out / dropped rows).
with f as (select sum(total_amount) as v from {{ ref('fact_order_items') }}),
     s as (select sum(price + freight_value) as v from {{ ref('stg_order_items') }}),
     m as (select sum(total_revenue) as v from {{ ref('mart_sales_daily') }})
select f.v as fact_total, s.v as staging_total, m.v as mart_total
from f, s, m
where abs(f.v - s.v) > 0.05 or abs(m.v - s.v) > 0.05
