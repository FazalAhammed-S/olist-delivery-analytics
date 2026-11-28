{{ config(materialized='table') }}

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
