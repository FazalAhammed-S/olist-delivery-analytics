"""Add the remaining staging models and tests to the dbt project."""

from pathlib import Path

DBT_DIR = Path(__file__).resolve().parent.parent / "dbt"

MODELS = {
    "stg_customers": ("customers", """
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix as zip_code_prefix,
    customer_city            as city,
    customer_state           as state"""),
    "stg_order_items": ("order_items", """
    order_id,
    try_to_number(order_item_id)             as order_item_id,
    product_id,
    seller_id,
    try_to_timestamp_ntz(shipping_limit_date) as shipping_limit_at,
    try_to_decimal(price, 12, 2)             as price,
    try_to_decimal(freight_value, 12, 2)     as freight_value"""),
    "stg_order_payments": ("order_payments", """
    order_id,
    try_to_number(payment_sequential)     as payment_sequential,
    payment_type,
    try_to_number(payment_installments)   as installments,
    try_to_decimal(payment_value, 12, 2)  as payment_value"""),
    "stg_order_reviews": ("order_reviews", """
    review_id,
    order_id,
    try_to_number(review_score)                   as review_score,
    review_comment_title                          as comment_title,
    review_comment_message                        as comment_message,
    try_to_timestamp_ntz(review_creation_date)    as created_at,
    try_to_timestamp_ntz(review_answer_timestamp) as answered_at"""),
    "stg_products": ("products", """
    p.product_id,
    coalesce(t.product_category_name_english,
             p.product_category_name, 'unknown') as category,
    try_to_number(p.product_weight_g)            as weight_g"""),
    "stg_sellers": ("sellers", """
    seller_id,
    seller_zip_code_prefix as zip_code_prefix,
    seller_city            as city,
    seller_state           as state"""),
}


def model_sql(name, source, columns):
    sql = f"select{columns}\nfrom {{{{ source('raw', '{source}') }}}}"
    if name == "stg_products":
        sql += (
            " as p\nleft join "
            "{{ source('raw', 'product_category_name_translation') }} as t\n"
            "    on p.product_category_name = t.product_category_name"
        )
    return sql + "\n"


SOURCES = [
    "orders", "customers", "order_items", "order_payments", "order_reviews",
    "products", "sellers", "product_category_name_translation",
]

sources_yml = (
    "version: 2\n\nsources:\n  - name: raw\n    database: OLIST\n"
    "    schema: RAW\n    tables:\n"
    + "".join(f"      - name: {s}\n" for s in SOURCES)
)

tests_yml = """\
version: 2

models:
  - name: stg_customers
    columns:
      - name: customer_id
        data_tests: [unique, not_null]
      - name: customer_unique_id
        data_tests: [not_null]
  - name: stg_products
    columns:
      - name: product_id
        data_tests: [unique, not_null]
  - name: stg_sellers
    columns:
      - name: seller_id
        data_tests: [unique, not_null]
  - name: stg_order_items
    columns:
      - name: order_id
        data_tests: [not_null]
      - name: price
        data_tests: [not_null]
  - name: stg_order_payments
    columns:
      - name: order_id
        data_tests: [not_null]
      - name: payment_value
        data_tests: [not_null]
  - name: stg_order_reviews
    columns:
      - name: order_id
        data_tests: [not_null]
      - name: review_score
        data_tests: [not_null]
"""

UNIQUE_TESTS = {
    "assert_unique_order_items": ("stg_order_items", "order_id, order_item_id"),
    "assert_unique_order_payments": ("stg_order_payments", "order_id, payment_sequential"),
}


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"Wrote {path.relative_to(DBT_DIR)}")


staging = DBT_DIR / "models" / "staging"
write(staging / "sources.yml", sources_yml)
write(staging / "staging_other.yml", tests_yml)
for name, (source, columns) in MODELS.items():
    write(staging / f"{name}.sql", model_sql(name, source, columns))
for name, (model, keys) in UNIQUE_TESTS.items():
    write(
        DBT_DIR / "tests" / f"{name}.sql",
        f"select {keys}\nfrom {{{{ ref('{model}') }}}}\ngroup by {keys}\nhaving count(*) > 1\n",
    )