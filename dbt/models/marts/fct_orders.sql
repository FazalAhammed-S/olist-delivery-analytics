{{ config(materialized='table') }}

-- One row per order. Items, payments and reviews are summarised
-- separately first, so joining them cannot double-count money.
with items as (
    select
        order_id,
        count(*)           as item_count,
        sum(price)         as items_value,
        sum(freight_value) as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
),
payments as (
    select order_id, sum(payment_value) as payment_value
    from {{ ref('stg_order_payments') }}
    group by order_id
),
reviews as (
    select order_id, review_score
    from {{ ref('stg_order_reviews') }}
    qualify row_number() over (
        partition by order_id order by answered_at desc, review_id
    ) = 1
)
select
    o.order_id,
    c.customer_unique_id,
    o.order_status,
    o.purchased_at::date          as order_date,
    o.delivered_at::date          as delivered_date,
    o.estimated_delivery_at::date as estimated_date,
    datediff('day', o.purchased_at, o.delivered_at)          as delivery_days,
    datediff('day', o.estimated_delivery_at, o.delivered_at) as days_vs_estimate,
    case
        when o.delivered_at is null then null
        when o.delivered_at::date > o.estimated_delivery_at::date then 1
        else 0
    end as is_late,
    coalesce(i.item_count, 0) as item_count,
    i.items_value,
    i.freight_value,
    p.payment_value,
    r.review_score
from {{ ref('stg_orders') }} as o
join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
left join items    as i on o.order_id = i.order_id
left join payments as p on o.order_id = p.order_id
left join reviews  as r on o.order_id = r.order_id
