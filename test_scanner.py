from app import app, get_historical_data, analyze_technicals, get_quant_options, calculate_liquidity_gravity
from scan_queries import build_universal_query, parse_tv_results

query = build_universal_query(direction="bullish", sieve_vol=True, limit=50)
tv_results = parse_tv_results(query.get_scanner_data()[1])
spy_history = get_historical_data('SPY')

print(f"Total TV candidates: {len(tv_results)}")
for c in tv_results:
    ticker = c['ticker']
    history = get_historical_data(ticker, interval='daily')
    if not history: continue
    tech = analyze_technicals(history, spy_history)
    if not tech['is_compressed']: continue
    
    print(f"\n{ticker} passed squeeze!")
    options = get_quant_options(ticker, max_spread=0.10, trade_direction="BULLISH")
    if not options:
        print(f"  -> No options found within spread/delta limits.")
        continue
    
    calls = [o for o in options if o.get("type", "").upper() == "CALL"]
    if not calls:
        print(f"  -> No calls found.")
        continue
        
    total_vol = sum(o.get('volume', 0) for o in calls)
    print(f"  -> Total call volume for target DTE: {total_vol} (Required: 10000)")
    
    top = calls[0]
    gravity = calculate_liquidity_gravity(top.get("bid_size", 0), top.get("ask_size", 0), "BULLISH")
    print(f"  -> Gravity check (Bid Size: {top.get('bid_size')}, Ask Size: {top.get('ask_size')}): {gravity}")
