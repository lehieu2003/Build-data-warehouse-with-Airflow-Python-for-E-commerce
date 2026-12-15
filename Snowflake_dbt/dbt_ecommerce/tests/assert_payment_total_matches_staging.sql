-- Fails if fact_payments total differs from staging payments total.
with f as (select sum(payment_value) as v from {{ ref('fact_payments') }}),
     s as (select sum(payment_value) as v from {{ ref('stg_payments') }})
select f.v as fact_total, s.v as staging_total
from f, s
where abs(f.v - s.v) > 0.05
