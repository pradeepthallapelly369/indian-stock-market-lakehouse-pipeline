{{ config(
    materialized='table',
    file_format='delta',
    partition_by=['trade_date']
) }}

with price_data as (
    select * from {{ ref('int_stock_daily_performance') }}
),
index_prices as (
    select * from {{ ref('stg_market_index_prices') }}
)

select
    md5(concat(cast(trade_date as string), symbol)) as stock_summary_key,
    symbol,
    trade_date,
    first_open_price,
    closing_price,
    intraday_high,
    intraday_low,
    total_volume,
    absolute_change,
    pct_change_from_prev_close,
    current_timestamp() as dbt_updated_at
from price_data
where symbol is not null
