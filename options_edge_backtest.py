import os
import sys
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Inject swing-trade-analyzer into path to borrow its engine
SWING_ANALYZER_PATH = "/Users/balajik/projects/swing-trade-analyzer/backend"
sys.path.append(SWING_ANALYZER_PATH)

from backtest.trade_simulator import simulate_trade

def calculate_atr(df, period=14):
    high = df['High']
    low = df['Low']
    close = df['Close']
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(alpha=1/period, min_periods=period).mean()

def calculate_ttm_squeeze(df):
    """
    Simulates TTM Squeeze: Bollinger Bands inside Keltner Channels.
    Returns boolean series.
    """
    # 20-period SMA
    sma = df['Close'].rolling(window=20).mean()
    # Bollinger Bands (20, 2)
    std = df['Close'].rolling(window=20).std()
    bb_upper = sma + (2 * std)
    bb_lower = sma - (2 * std)
    
    # Keltner Channels (20, 1.5 * ATR)
    atr = calculate_atr(df, 20)
    kc_upper = sma + (1.5 * atr)
    kc_lower = sma - (1.5 * atr)
    
    # Squeeze is on when BB is completely inside KC
    squeeze_on = (bb_upper < kc_upper) & (bb_lower > kc_lower)
    return squeeze_on

def get_options_iq_score(stock_df, date_idx):
    """
    Evaluates the 'Fantastic 4-Sieve' (Kinetic Timing) on historical equity data.
    Returns True if the setup triggered on this day.
    """
    if date_idx < 50:
        return False
        
    prices = stock_df['Close'].iloc[:date_idx+1]
    volumes = stock_df['Volume'].iloc[:date_idx+1]
    
    current_price = prices.iloc[-1]
    
    # 1. Trend Alignment (Price > 200 SMA)
    if len(prices) < 200:
        return False
    sma200 = prices.iloc[-200:].mean()
    if current_price < sma200:
        return False
        
    # 2. RVOL > 1.5 (Footprint)
    current_vol = volumes.iloc[-1]
    avg_vol_50 = volumes.iloc[-50:].mean()
    if avg_vol_50 == 0 or (current_vol / avg_vol_50) < 1.5:
        return False
        
    # 3. TTM Squeeze (Fractal Compression)
    # We need a rolling window for this date
    recent_df = stock_df.iloc[max(0, date_idx-50):date_idx+1]
    squeeze = calculate_ttm_squeeze(recent_df)
    if not squeeze.iloc[-1]:
        return False
        
    # NOTE: We cannot cleanly test IV/HV historically without paid options data.
    # But testing Squeeze + RVOL + Trend proves if the underlying actually breaks out.
    return True


def run_options_iq_proxy_backtest(tickers, start_date='2020-01-01', end_date='2024-12-31'):
    print(f"\n{'='*70}")
    print("OPTIONS IQ GEMINI: Proxy Equity Backtest")
    print(f"{'='*70}")
    print(f"Engine: swing-trade-analyzer trade_simulator.py (Standard 5-15 Days)")
    print("Sieve: TTM Squeeze + RVOL > 1.5 + Price > 200 SMA")
    print("Target: +8% (MFE Proxy for Options Win)")
    print("Stop: Structural Swing Low (MAE Proxy for Theta Decay)")
    print(f"{'='*70}\n")
    
    all_trades = []
    
    for ticker in tickers:
        print(f"Testing {ticker}...")
        buffer_start = (datetime.strptime(start_date, '%Y-%m-%d') - timedelta(days=300)).strftime('%Y-%m-%d')
        stock_df = yf.download(ticker, start=buffer_start, end=end_date, progress=False)
        
        if stock_df.empty:
            continue
            
        if isinstance(stock_df.columns, pd.MultiIndex):
            stock_df.columns = stock_df.columns.get_level_values(0)
            
        cooldown = 0
        signals = 0
        
        for i in range(200, len(stock_df) - 15):
            if cooldown > 0:
                cooldown -= 1
                continue
                
            date = stock_df.index[i]
            if date < pd.Timestamp(start_date):
                continue
                
            is_setup = get_options_iq_score(stock_df, i)
            
            if is_setup:
                # Borrowing the Standard holding period (5-15 days, 8% target, trailing 10 EMA)
                # This tests if the stock makes a clean kinetic move without huge drawdown.
                result = simulate_trade(stock_df, entry_idx=i, holding_period='standard')
                
                trade = {
                    'ticker': ticker,
                    'entry_date': date.strftime('%Y-%m-%d'),
                    'result': result['result'],
                    'return_pct': result['return_pct'],
                    'mfe': result['max_favorable_excursion'],
                    'mae': result['max_adverse_excursion'],
                    'days_held': result['days_held'],
                    'exit_reason': result['exit_reason']
                }
                all_trades.append(trade)
                signals += 1
                cooldown = result['days_held'] + 5
                
        print(f"  -> Found {signals} validated setups.")

    if not all_trades:
        print("\nNo setups found!")
        return
        
    df = pd.DataFrame(all_trades)
    
    # Calculate Stats
    wins = len(df[df['result'] == 'win'])
    losses = len(df[df['result'] == 'loss'])
    win_rate = wins / len(df) * 100
    
    avg_mfe = df['mfe'].mean()
    avg_mae = df['mae'].mean()
    avg_days = df['days_held'].mean()
    
    print(f"\n{'='*70}")
    print("BACKTEST RESULTS: OPTIONS IQ KINETIC SETUP")
    print(f"{'='*70}")
    print(f"Total Trades: {len(df)}")
    print(f"Win Rate:     {win_rate:.1f}%")
    print(f"Avg MFE:      +{avg_mfe:.2f}% (Peak profit excursion)")
    print(f"Avg MAE:      -{avg_mae:.2f}% (Peak drawdown)")
    print(f"Avg Hold:     {avg_days:.1f} days")
    print(f"{'='*70}")
    print("OPTIONS EXPECTANCY TRANSLATION:")
    print(f"If a stock hits +{avg_mfe:.1f}% in {avg_days:.1f} days, a 0.50 Delta option")
    print("has strong structural momentum to outpace standard theta decay.")
    print("\n*Note: This tests the kinetic-timing proxy on the underlying only.")
    print("Historical IV/HV validation is still pending.")

if __name__ == "__main__":
    # Test on some high liquidity, high IV names
    test_universe = ['NVDA', 'TSLA', 'AAPL', 'AMD', 'META']
    run_options_iq_proxy_backtest(test_universe, start_date='2021-01-01', end_date='2024-01-01')
