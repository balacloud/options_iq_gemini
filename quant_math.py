import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands
import datetime
import pytz

def calculate_historical_volatility(price_data_json, window=30):
    """
    Calculates annualized Historical Volatility (HV) using log returns.
    Standard institutional calculation: StdDev(Log Returns) * Sqrt(252).
    """
    try:
        df = pd.DataFrame(price_data_json)
        df['close'] = df['close'].astype(float)
        
        # Calculate log returns
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        
        # Standard deviation of log returns
        stdev = df['log_return'].tail(window).std()
        
        # Annualize (252 trading days)
        hv = stdev * np.sqrt(252)
        return float(hv)
    except Exception as e:
        print(f"HV Calculation Error: {e}")
        return 0.0

def analyze_technicals(price_data_json, spy_data_json=None):
    """
    Quant Architect Math Module.
    Uses Vectorized operations (Pandas) for high-performance signal detection.
    
    Logic:
    1. Trend: SMA 200 (Price > SMA 200 = UPTREND)
    2. Momentum: RSI 14
    3. Compression: Bollinger Band Width (Squeeze Detection)
    4. Relative Strength (RS): Outperforming SPY over last 60 days.
    5. Volume Conviction: Current volume > 150% of 20-day average.
    """
    try:
        # Convert JSON to DataFrame
        df = pd.DataFrame(price_data_json)
        df['close'] = df['close'].astype(float)
        df['volume'] = df['volume'].astype(float)
        
        # 1. Trend Calculation (SMA 200)
        if len(df) >= 200:
            df['sma200'] = df['close'].rolling(window=200).mean()
            current_sma200 = df['sma200'].iloc[-1]
            current_price = df['close'].iloc[-1]
            trend = "UPTREND" if current_price > current_sma200 else "DOWNTREND"
        else:
            trend = "INSUFFICIENT_DATA"
            
        # 2. Momentum (RSI 14)
        rsi_io = RSIIndicator(close=df['close'], window=14)
        current_rsi = round(rsi_io.rsi().iloc[-1], 2)
        
        # 3. Compression Status (Bollinger Band Width)
        bb = BollingerBands(close=df['close'], window=20, window_dev=2)
        df['bb_high'] = bb.bollinger_hband()
        df['bb_low'] = bb.bollinger_lband()
        df['bb_mid'] = bb.bollinger_mavg()
        df['bbw'] = (df['bb_high'] - df['bb_low']) / df['bb_mid']
        current_bbw = df['bbw'].iloc[-1]
        
        if len(df) >= 60:
            last_60_bbw = df['bbw'].tail(60)
            percentile = float((last_60_bbw < current_bbw).mean() * 100)
            is_compressed = bool(percentile < 10)
        else:
            percentile = None
            is_compressed = False

        # 4. Relative Strength (RS) vs SPY
        outperforming = False
        if spy_data_json and len(df) >= 60:
            spy_df = pd.DataFrame(spy_data_json)
            spy_df['close'] = spy_df['close'].astype(float)
            
            if len(spy_df) >= 60:
                ticker_return = (df['close'].iloc[-1] / df['close'].iloc[-60]) - 1
                spy_return = (spy_df['close'].iloc[-1] / spy_df['close'].iloc[-60]) - 1
                outperforming = bool(ticker_return > spy_return)

        # 5. Volume Conviction (Time-Adjusted RVOL)
        volume_breakout = False
        if len(df) >= 20:
            avg_volume = df['volume'].rolling(window=20).mean().iloc[-1]
            current_volume = df['volume'].iloc[-1]
            
            try:
                est = pytz.timezone('US/Eastern')
                now = datetime.datetime.now(est)
                
                market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
                market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
                
                latest_date_str = df['date'].iloc[-1] if 'date' in df.columns else None
                
                if latest_date_str == now.strftime('%Y-%m-%d') and market_open < now < market_close:
                    elapsed_minutes = (now - market_open).total_seconds() / 60.0
                    time_fraction = max(elapsed_minutes / 390.0, 0.01)
                    expected_volume = avg_volume * time_fraction
                    volume_breakout = bool(current_volume > (expected_volume * 1.5))
                else:
                    volume_breakout = bool(current_volume > (avg_volume * 1.5))
            except Exception:
                # Fallback if pytz is missing or date parsing fails
                volume_breakout = bool(current_volume > (avg_volume * 1.5))

        return {
            "rsi": float(current_rsi),
            "trend": str(trend),
            "is_compressed": is_compressed,
            "bbw_percentile": round(percentile, 2) if percentile is not None else None,
            "outperforming": outperforming,
            "volume_breakout": volume_breakout
        }
    except Exception as e:
        print(f"Quant Math Error: {e}")
        return {
            "rsi": None,
            "trend": "ERROR",
            "is_compressed": False,
            "outperforming": False,
            "volume_breakout": False,
            "error": str(e)
        }

def calculate_liquidity_gravity(bid_size, ask_size, trade_direction="BULLISH"):
    """
    Phase 11: Liquidity Gravity Indicator.
    Detects Supply Walls (Ask depth >> Bid depth) and Demand Walls (Bid depth >> Ask depth).
    Returns False if the trade direction faces a massive wall, True if safe.
    """
    if bid_size == 0 and ask_size == 0:
        return False # Empty spread

    if trade_direction.upper() == "BULLISH":
        # Call option: Supply wall exists if Ask is >= 3x larger than Bid AND Ask >= 50
        if ask_size < 50:
            return True
        if bid_size > 0 and ask_size >= (3 * bid_size):
            return False
        if bid_size == 0 and ask_size >= 50:
            return False
    elif trade_direction.upper() == "BEARISH":
        # Put option: Demand wall exists if Bid is >= 3x larger than Ask AND Bid >= 50
        if bid_size < 50:
            return True
        if ask_size > 0 and bid_size >= (3 * ask_size):
            return False
        if ask_size == 0 and bid_size >= 50:
            return False
            
    return True
