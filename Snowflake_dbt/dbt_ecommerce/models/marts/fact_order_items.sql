-- Grain: ONE ORDER ITEM (order_id + order_item_id).
-- Payments are intentionally NOT joined here: orders can have several payment
-- rows, and joining them fans out item rows (inflated revenue by ~4.6%).
-- All *_key columns are surrogate keys looked up from the dimensions.
with order_items as (
    select
        o.order_id,
        i.order_item_id,
        o.customer_id,
        i.product_id,
        i.seller_id,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        i.price,
        i.freight_value
    from {{ ref('stg_orders') }} as o
    inner join {{ ref('stg_order_items') }} as i
        on o.order_id = i.order_id
)

select
    oi.order_id,
    oi.order_item_id,
    c.customer_key,
    p.product_key,
    s.seller_key,
    coalesce(g.geolocation_key, -1) as geolocation_key,
    cast(oi.order_purchase_timestamp as date) as order_date_key,
    oi.order_status,
    oi.price,
    oi.freight_value,
    oi.price + oi.freight_value as total_amount,
    {{ dbt.datediff('oi.order_purchase_timestamp', 'oi.order_delivered_customer_date', 'day') }} as delivery_time,
    {{ dbt.datediff('oi.order_purchase_timestamp', 'oi.order_estimated_delivery_date', 'day') }} as estimated_delivery_time
from order_items as oi
left join {{ ref('dim_customers') }} as c on oi.customer_id = c.customer_id
left join {{ ref('dim_products') }} as p on oi.product_id = p.product_id
left join {{ ref('dim_sellers') }} as s on oi.seller_id = s.seller_id
left join {{ ref('dim_geolocation') }} as g on c.customer_zip_code_prefix = g.geolocation_zip_code_prefix
