with deduped as (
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
)

select * from deduped

union all

-- Unknown member: facts whose customer zip is missing from the geolocation
-- source point here (key -1) instead of NULL, so no revenue drops out of city reports.
select
    -1 as geolocation_key,
    '00000' as geolocation_zip_code_prefix,
    cast(null as float) as geolocation_lat,
    cast(null as float) as geolocation_lng,
    'Unknown' as geolocation_city,
    'NA' as geolocation_state
