-- Stage Indian equity market indices such as NIFTY 50
with source_data as (
    select
        cast(symbol as string) as symbol,
        cast(trade_datetime as timestamp) as trade_datetime,
        cast(trade_date as date) as trade_date,
        cast(open_price as double) as open_price,
        cast(high_price as double) as high_price,
        cast(low_price as double) as low_price,
        cast(close_price as double) as close_price,
        cast(adj_close_price as double) as adj_close_price,
        cast(volume as bigint) as volume,
        cast(source_provider as string) as source_provider,
        cast(ingested_at_utc as timestamp) as ingested_at_utc
    from {{ source('market_data', 'market_index_prices') }}
)

select
    upper(trim(symbol)) as symbol,
    trade_datetime,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    adj_close_price,
    volume,
    lower(trim(source_provider)) as source_provider,
    ingested_at_utc
from source_data
where symbol is not null
