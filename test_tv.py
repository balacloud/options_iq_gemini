from tradingview_screener import Query, col
query = (Query().set_index('SYML:SP;SPX').select('name', 'close', 'volume', 'SMA50', 'SMA200', 'RSI', 'ADX', 'relative_volume_10d_calc'))
count, df = query.limit(2).get_scanner_data()
print(df.columns)
print(df.iloc[0].to_dict())
