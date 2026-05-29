select
    cast(order_id as varchar) as order_id,
    cast(payment_sequential as integer) as payment_sequential,
    lower(cast(payment_type as varchar)) as payment_type,
    coalesce(cast(payment_installments as integer), 1) as payment_installments,
    cast(payment_value as number(18, 2)) as payment_value
from {{ source('raw', 'RAW_PAYMENTS') }}
