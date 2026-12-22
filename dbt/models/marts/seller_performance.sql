{{ config(materialized='table') }}

with seller_orders as (
    select distinct
        i.seller_id,
        i.order_id,
        o.is_late
    from {{ ref('fct_order_items') }} as i
    join {{ ref('fct_orders') }} as o
        on i.order_id = o.order_id
    where o.is_late is not null
),

sales as (
    select seller_id, sum(price) as item_sales
    from {{ ref('fct_order_items') }}
    group by seller_id
)

select
    so.seller_id,
    s.city,
    s.state,
    sa.item_sales,
    count(*)                as order_count,
    sum(so.is_late)         as late_orders,
    sum(so.is_late) / count(*) as late_rate
from seller_orders as so
join {{ ref('stg_sellers') }} as s
    on so.seller_id = s.seller_id
join sales as sa
    on so.seller_id = sa.seller_id
group by so.seller_id, s.city, s.state, sa.item_sales