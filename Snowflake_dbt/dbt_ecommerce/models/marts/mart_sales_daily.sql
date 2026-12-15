select
    order_date_key as order_date,
    count(distinct order_id) as order_count,
    round(sum(total_amount), 2) as total_revenue,
    round(sum(total_amount) / nullif(count(distinct order_id), 0), 2) as average_order_value
from {{ ref('fact_order_items') }}
group by order_date_key
