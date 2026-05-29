select
    row_number() over (order by payment_type, payment_installments) as payment_key,
    payment_type,
    payment_installments
from {{ ref('stg_payments') }}
group by payment_type, payment_installments
