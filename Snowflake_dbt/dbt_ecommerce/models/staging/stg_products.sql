select
    cast(product_id as varchar) as product_id,
    cast(product_category_name as varchar) as product_category_name,
    cast(product_name_length as integer) as product_name_length,
    cast(product_description_length as integer) as product_description_length,
    cast(product_photos_qty as integer) as product_photos_qty,
    coalesce(cast(product_weight_g as integer), 0) as product_weight_g,
    coalesce(cast(product_length_cm as float), 0) as product_length_cm,
    coalesce(cast(product_height_cm as float), 0) as product_height_cm,
    coalesce(cast(product_width_cm as float), 0) as product_width_cm
from {{ source('raw', 'RAW_PRODUCTS') }}
