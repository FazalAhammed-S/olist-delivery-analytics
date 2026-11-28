{{ config(materialized='table') }}

select product_id, category, weight_g
from {{ ref('stg_products') }}
