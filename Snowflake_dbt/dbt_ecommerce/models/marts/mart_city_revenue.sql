select
    g.geolocation_city,
    g.geolocation_state,
    count(distinct f.order_id) as order_count,
    round(sum(f.total_amount), 2) as total_revenue
from {{ ref('fact_orders') }} as f
left join {{ ref('dim_geolocation') }} as g
    on f.geolocation_key = g.geolocation_zip_code_prefix
group by
    g.geolocation_city,
    g.geolocation_state
