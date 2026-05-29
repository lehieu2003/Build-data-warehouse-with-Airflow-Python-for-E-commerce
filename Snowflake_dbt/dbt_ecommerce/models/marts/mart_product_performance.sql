select
    f.product_key as product_id,
    p.product_category_name,
    p.product_category_name_english,
    count(distinct f.order_id) as order_count,
    count(*) as total_quantity,
    round(sum(f.total_amount), 2) as total_revenue,
    round(avg(f.price), 2) as avg_item_price
from {{ ref('fact_orders') }} as f
left join {{ ref('dim_products') }} as p
    on f.product_key = p.product_id
where f.product_key is not null
group by
    f.product_key,
    p.product_category_name,
    p.product_category_name_english
