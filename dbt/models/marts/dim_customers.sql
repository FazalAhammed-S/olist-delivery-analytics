{{ config(materialized='table') }}

-- One row per real person, using their most recent location
select
    c.customer_unique_id,
    c.city,
    c.state
from {{ ref('stg_customers') }} as c
join {{ ref('stg_orders') }} as o on c.customer_id = o.customer_id
qualify row_number() over (
    partition by c.customer_unique_id order by o.purchased_at desc, o.order_id
) = 1
