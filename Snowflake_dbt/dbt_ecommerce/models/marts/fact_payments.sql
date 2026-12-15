-- Grain: ONE PAYMENT LINE of an order (order_id + payment_sequential).
-- Shares conformed dimensions (customer, date) with fact_order_items but is
-- never joined to it directly.
select
    pay.order_id,
    pay.payment_sequential,
    c.customer_key,
    dp.payment_key,
    cast(o.order_purchase_timestamp as date) as order_date_key,
    pay.payment_value
from {{ ref('stg_payments') }} as pay
left join {{ ref('stg_orders') }} as o on pay.order_id = o.order_id
left join {{ ref('dim_customers') }} as c on o.customer_id = c.customer_id
left join {{ ref('dim_payments') }} as dp
    on pay.payment_type = dp.payment_type
    and pay.payment_installments = dp.payment_installments
