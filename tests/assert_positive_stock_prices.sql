select
    symbol,
    trade_datetime,
    close_price
from {{ ref('stg_stock_prices') }}
where close_price <= 0
