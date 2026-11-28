select
    order_id,
    customer_id,
    order_status,
    try_to_timestamp_ntz(order_purchase_timestamp)      as purchased_at,
    try_to_timestamp_ntz(order_approved_at)             as approved_at,
    try_to_timestamp_ntz(order_delivered_carrier_date)  as shipped_at,
    try_to_timestamp_ntz(order_delivered_customer_date) as delivered_at,
    try_to_timestamp_ntz(order_estimated_delivery_date) as estimated_delivery_at
from {{ source('raw', 'orders') }}
