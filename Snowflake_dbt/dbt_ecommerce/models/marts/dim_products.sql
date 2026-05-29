select
    row_number() over (order by p.product_id) as product_key,
    p.product_id,
    p.product_category_name,
    coalesce(t.product_category_name_english, 'Unknown') as product_category_name_english,
    p.product_name_length,
    p.product_description_length,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,
    current_date as last_updated
from {{ ref('stg_products') }} as p
left join {{ ref('stg_product_category_name_translation') }} as t
    on p.product_category_name = t.product_category_name
