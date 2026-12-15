select
    g.geolocation_city,
    g.geolocation_state,
    count(distinct f.order_id) as order_count,
    round(sum(f.total_amount), 2) as total_revenue
from {{ ref('fact_order_items') }} as f
inner join {{ ref('dim_geolocation') }} as g
    on f.geolocation_key = g.geolocation_key
group by
    g.geolocation_city,
    g.geolocation_state
