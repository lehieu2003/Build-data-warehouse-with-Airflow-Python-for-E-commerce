select
    cast(product_category_name as varchar) as product_category_name,
    cast(product_category_name_english as varchar) as product_category_name_english
from {{ source('raw', 'RAW_PRODUCT_CATEGORY_NAME_TRANSLATION') }}
