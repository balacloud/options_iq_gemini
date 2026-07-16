import pandas as pd
from tradingview_screener import Query, col

def build_universal_query(direction='bullish', sieve_vol=True, limit=20):
    """
    Constructs the TradingView Screener Query for Options IQ Universal Scanner.
    Offloads Trend, Liquidity, and Volume Breakout to TV servers.
    """
    query = (Query()
             .set_index('SYML:SP;SPX')
             .select('name', 'close', 'volume', 'SMA50', 'SMA200', 'RSI', 'ADX', 
                     'relative_volume_10d_calc', 'Volatility.D', 'BB.width'))

    # Liquidity Gate
    min_adv = 5000000
    query = query.where(col('volume') >= min_adv)

    # Volume Conviction Gate (Sieve 4)
    rvol_broad = 1.2 if sieve_vol else 1.0
    query = query.where(col('relative_volume_10d_calc') >= rvol_broad)

    # Trend Gate
    if direction == 'bullish':
        query = query.where(col('close') > col('SMA50'), col('SMA50') > col('SMA200'), col('RSI') >= 50)
    elif direction == 'bearish':
        query = query.where(col('close') < col('SMA50'), col('SMA50') < col('SMA200'), col('RSI') <= 50)

    # Order by RVOL for volume conviction
    query = query.order_by('relative_volume_10d_calc', ascending=False)
    query = query.limit(limit)
    
    return query

def _safe_float(val, default=0.0):
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default

def _safe_int(val, default=0):
    try:
        return int(val) if val is not None else default
    except (ValueError, TypeError):
        return default

def parse_tv_results(results_df):
    """
    Parses the TradingView screener DataFrame into a clean list of dicts.
    """
    candidates = []
    if results_df is None or results_df.empty:
        return candidates
        
    for _, row in results_df.iterrows():
        try:
            ticker = row.get('ticker', '')
            if ':' in str(ticker):
                ticker = str(ticker).split(':')[-1]
                
            candidates.append({
                'ticker': ticker,
                'name': str(row.get('name', '')),
                'price': _safe_float(row.get('close')),
                'volume': _safe_int(row.get('volume')),
                'sma50': _safe_float(row.get('SMA50')),
                'sma200': _safe_float(row.get('SMA200')),
                'rsi': _safe_float(row.get('RSI')),
                'adx': _safe_float(row.get('ADX')),
                'rvol': _safe_float(row.get('relative_volume_10d_calc')),
                'volatility_d': _safe_float(row.get('Volatility.D')),
                'bb_width': _safe_float(row.get('BB.width'))
            })
        except Exception as e:
            print(f"Error parsing TV row: {e}")
            continue
            
    return candidates
