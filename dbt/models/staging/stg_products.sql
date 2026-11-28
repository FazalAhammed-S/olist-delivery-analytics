select
    p.product_id,
    coalesce(t.product_category_name_english,
             p.product_category_name, 'unknown') as category,
    try_to_number(p.product_weight_g)            as weight_g
from {{ source('raw', 'products') }} as p
left join {{ source('raw', 'product_category_name_translation') }} as t
    on p.product_category_name = t.product_category_name
