select
    review_id,
    order_id,
    try_to_number(review_score)                   as review_score,
    review_comment_title                          as comment_title,
    review_comment_message                        as comment_message,
    try_to_timestamp_ntz(review_creation_date)    as created_at,
    try_to_timestamp_ntz(review_answer_timestamp) as answered_at
from {{ source('raw', 'order_reviews') }}
