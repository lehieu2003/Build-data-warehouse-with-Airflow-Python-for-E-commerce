with orders_items as (
    select
        o.order_id,
        o.customer_id,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_approved_at,
        o.order_delivered_carrier_date,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        i.price,
        i.freight_value
    from {{ ref('stg_orders') }} as o
    left join {{ ref('stg_order_items') }} as i
        on o.order_id = i.order_id
),

joined as (
    select
        oi.*,
        p.payment_type,
        p.payment_installments,
        p.payment_value,
        c.customer_zip_code_prefix
    from orders_items as oi
    left join {{ ref('stg_payments') }} as p
        on oi.order_id = p.order_id
    left join {{ ref('stg_customers') }} as c
        on oi.customer_id = c.customer_id
)

select
    order_id,
    customer_id as customer_key,
    product_id as product_key,
    seller_id as seller_key,
    customer_zip_code_prefix as geolocation_key,
    dense_rank() over (order by payment_type, payment_installments) as payment_key,
    cast(order_purchase_timestamp as date) as order_date_key,
    order_status,
    price,
    freight_value,
    coalesce(price, 0) + coalesce(freight_value, 0) as total_amount,
    payment_value,
    datediff(day, order_purchase_timestamp, order_delivered_customer_date) as delivery_time,
    datediff(day, order_purchase_timestamp, order_estimated_delivery_date) as estimated_delivery_time
from joined
