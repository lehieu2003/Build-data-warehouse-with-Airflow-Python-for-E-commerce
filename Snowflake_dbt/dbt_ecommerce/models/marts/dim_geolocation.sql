select
    row_number() over (order by geolocation_zip_code_prefix) as geolocation_key,
    geolocation_zip_code_prefix,
    geolocation_lat,
    geolocation_lng,
    geolocation_city,
    geolocation_state
from {{ ref('stg_geolocation') }}
qualify row_number() over (
    partition by geolocation_zip_code_prefix
    order by geolocation_city, geolocation_state
) = 1
