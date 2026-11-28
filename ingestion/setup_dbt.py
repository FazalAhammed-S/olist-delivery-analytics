"""Create the starter dbt project and your local dbt profile."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")

FILES = {
    "dbt_project.yml": """\
name: olist
version: "1.0.0"
profile: olist
model-paths: ["models"]

models:
  olist:
    staging:
      +materialized: view
""",
    "models/staging/sources.yml": """\
version: 2

sources:
  - name: raw
    database: OLIST
    schema: RAW
    tables:
      - name: orders
""",
    "models/staging/stg_orders.sql": """\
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
""",
    "models/staging/staging.yml": """\
version: 2

models:
  - name: stg_orders
    columns:
      - name: order_id
        data_tests: [unique, not_null]
      - name: customer_id
        data_tests: [not_null]
      - name: purchased_at
        data_tests: [not_null]
""",
    ".gitignore": "target/\nlogs/\ndbt_packages/\n",
}

for name, content in FILES.items():
    path = PROJECT_DIR / "dbt" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        print(f"Kept existing {path}")
    else:
        path.write_text(content, encoding="utf-8")
        print(f"Created {path}")

key_path = (Path.home() / ".snowflake" / "olist_key.p8").as_posix()
profile = f"""\
olist:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: "{os.environ['SNOWFLAKE_ACCOUNT']}"
      user: "{os.environ['SNOWFLAKE_USER']}"
      private_key_path: "{key_path}"
      role: ACCOUNTADMIN
      warehouse: OLIST_WH
      database: OLIST
      schema: ANALYTICS
      threads: 4
"""
profile_path = Path.home() / ".dbt" / "profiles.yml"
profile_path.parent.mkdir(exist_ok=True)
if profile_path.exists():
    print(f"{profile_path} already exists, not changed")
else:
    profile_path.write_text(profile, encoding="utf-8")
    print(f"Created {profile_path}")