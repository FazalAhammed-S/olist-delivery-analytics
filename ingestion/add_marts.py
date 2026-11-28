"""Add fact and dimension models (star schema) to the dbt project."""

from pathlib import Path

DBT_DIR = Path(__file__).resolve().parent.parent / "dbt"
CONFIG = "{{ config(materialized='table') }}\n\n"

MODELS = {
    "dim_customers": """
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
""",
    "dim_products": """
select product_id, category, weight_g
from {{ ref('stg_products') }}
""",
    "dim_sellers": """
select seller_id, city, state
from {{ ref('stg_sellers') }}
""",
    "dim_date": """
with days as (
    select dateadd('day', row_number() over (order by seq4()) - 1,
                   '2016-01-01'::date) as date_day
    from table(generator(rowcount => 1096))
)
select
    date_day,
    year(date_day)      as year,
    month(date_day)     as month,
    monthname(date_day) as month_name,
    dayname(date_day)   as day_name
from days
""",
    "fct_orders": """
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
""",
    "fct_order_items": """
select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    price,
    freight_value
from {{ ref('stg_order_items') }}
""",
}

TESTS = """\
version: 2

models:
  - name: dim_customers
    columns:
      - name: customer_unique_id
        data_tests: [unique, not_null]
  - name: dim_products
    columns:
      - name: product_id
        data_tests: [unique, not_null]
  - name: dim_sellers
    columns:
      - name: seller_id
        data_tests: [unique, not_null]
  - name: dim_date
    columns:
      - name: date_day
        data_tests: [unique, not_null]
  - name: fct_orders
    columns:
      - name: order_id
        data_tests: [unique, not_null]
      - name: customer_unique_id
        data_tests: [not_null]
"""

marts = DBT_DIR / "models" / "marts"
marts.mkdir(parents=True, exist_ok=True)
for name, query in MODELS.items():
    (marts / f"{name}.sql").write_text(CONFIG + query.lstrip(), encoding="utf-8")
    print(f"Wrote models/marts/{name}.sql")
(marts / "marts.yml").write_text(TESTS, encoding="utf-8")
print("Wrote models/marts/marts.yml")