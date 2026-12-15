-- Fails (returns rows) if any (order_id, order_item_id) appears more than once.
select order_id, order_item_id, count(*) as n
from {{ ref('fact_order_items') }}
group by order_id, order_item_id
having count(*) > 1
