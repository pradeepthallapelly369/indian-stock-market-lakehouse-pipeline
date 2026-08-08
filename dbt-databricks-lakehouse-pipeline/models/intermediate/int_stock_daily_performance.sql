with price_data as (
    select * from {{ ref('stg_stock_prices') }}
),
ranked as (
    select
        symbol,
        trade_date,
        open_price,
        close_price,
        high_price,
        low_price,
        volume,
        lag(close_price) over (partition by symbol order by trade_date) as prev_close_price,
        row_number() over (partition by symbol, trade_date order by trade_datetime desc) as latest_row_for_day
    from price_data
)

select
    symbol,
    trade_date,
    max(open_price) as first_open_price,
    max(close_price) as closing_price,
    max(high_price) as intraday_high,
    min(low_price) as intraday_low,
    sum(volume) as total_volume,
    max(case when latest_row_for_day = 1 then close_price end) as latest_close_price,
    (max(case when latest_row_for_day = 1 then close_price end) - max(prev_close_price)) as absolute_change,
    case 
        when max(prev_close_price) is null or max(prev_close_price) = 0 then null
        else ((max(case when latest_row_for_day = 1 then close_price end) - max(prev_close_price)) / max(prev_close_price)) * 100
    end as pct_change_from_prev_close
from ranked
where trade_date is not null
group by 1, 2
