select
    lpad(cast(geolocation_zip_code_prefix as varchar), 5, '0') as geolocation_zip_code_prefix,
    cast(geolocation_lat as float) as geolocation_lat,
    cast(geolocation_lng as float) as geolocation_lng,
    initcap(cast(geolocation_city as varchar)) as geolocation_city,
    upper(cast(geolocation_state as varchar)) as geolocation_state
from {{ source('raw', 'RAW_GEOLOCATION') }}
