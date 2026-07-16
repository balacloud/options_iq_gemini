import unittest
import pandas as pd
import numpy as np
from datetime import datetime
from unittest.mock import patch
from quant_math import calculate_historical_volatility, analyze_technicals, calculate_liquidity_gravity

# Helper to generate synthetic price data
def generate_price_data(num_days=250, start_price=100.0, trend=0.0, volatility=0.02):
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=num_days).strftime('%Y-%m-%d').tolist()
    
    # Generate random walk with drift
    returns = np.random.normal(loc=trend, scale=volatility, size=num_days)
    prices = start_price * np.exp(np.cumsum(returns))
    
    # Base volume
    volumes = np.random.normal(loc=1_000_000, scale=200_000, size=num_days)
    volumes = np.maximum(volumes, 100_000) # prevent negative volume
    
    return [
        {"date": d, "close": p, "volume": v} for d, p, v in zip(dates, prices, volumes)
    ]

class TestQuantMath(unittest.TestCase):
    
    def test_calculate_historical_volatility_standard(self):
        # Generate stable price data
        data = generate_price_data(num_days=40, volatility=0.01)
        hv = calculate_historical_volatility(data, window=30)
        
        # With volatility=0.01 daily, annualized should be ~0.01 * sqrt(252) = ~0.158
        assert isinstance(hv, float)
        assert 0.10 < hv < 0.20
        
    def test_calculate_historical_volatility_empty_data(self):
        assert calculate_historical_volatility([]) == 0.0
        
    def test_analyze_technicals_trend(self):
        # Generate explicit uptrend data (price goes up constantly)
        data = generate_price_data(num_days=210, trend=0.005)
        res = analyze_technicals(data)
        assert res['trend'] == "UPTREND"
        
        # Generate explicit downtrend data
        data_down = generate_price_data(num_days=210, trend=-0.005)
        res_down = analyze_technicals(data_down)
        assert res_down['trend'] == "DOWNTREND"
        
    def test_analyze_technicals_insufficient_data(self):
        data = generate_price_data(num_days=50) # Need 200 for SMA
        res = analyze_technicals(data)
        assert res['trend'] == "INSUFFICIENT_DATA"

    def test_analyze_technicals_squeeze(self):
        # Generate 70 days of data
        data = generate_price_data(num_days=70)
        
        # Force the last few days to be extremely compressed (low volatility)
        # by making the prices exactly the same
        last_price = data[-5]['close']
        for i in range(-5, 0):
            data[i]['close'] = last_price
            
        res = analyze_technicals(data)
        # It should detect a squeeze (percentile < 10)
        assert res['is_compressed'] is True
        assert res['bbw_percentile'] < 10.0
        
    def test_analyze_technicals_no_squeeze(self):
        # Generate highly volatile recent data
        data = generate_price_data(num_days=70)
        
        # Force the last few days to be extremely volatile
        data[-1]['close'] *= 1.50
        data[-2]['close'] *= 0.50
        
        res = analyze_technicals(data)
        assert res['is_compressed'] is False
        assert res['bbw_percentile'] > 50.0

    @patch('quant_math.datetime')
    def test_analyze_technicals_volume_breakout_time_adjusted(self, mock_datetime):
        # Mock time to be middle of the trading day (12:00 PM EST)
        import pytz
        est = pytz.timezone('US/Eastern')
        mock_now = est.localize(datetime(2026, 7, 15, 12, 0, 0)) # 2.5 hours into 6.5 hr day (~38% of day)
        mock_datetime.datetime.now.return_value = mock_now
        
        # Create 25 days of data
        data = generate_price_data(num_days=25)
        avg_vol = np.mean([d['volume'] for d in data[-21:-1]])
        
        # Current day's volume is exactly avg_vol.
        # Since we are only 38% through the day, this means the volume is pacing at >250% of normal!
        data[-1]['date'] = mock_now.strftime('%Y-%m-%d')
        data[-1]['volume'] = avg_vol 
        
        res = analyze_technicals(data)
        assert res['volume_breakout'] is True
        
    def test_analyze_technicals_outperforming_spy(self):
        ticker_data = generate_price_data(num_days=70, trend=0.01)  # High return
        spy_data = generate_price_data(num_days=70, trend=0.001)    # Low return
        
        res = analyze_technicals(ticker_data, spy_data_json=spy_data)
        assert res['outperforming'] is True

    def test_analyze_technicals_underperforming_spy(self):
        ticker_data = generate_price_data(num_days=70, trend=0.001) 
        spy_data = generate_price_data(num_days=70, trend=0.01)    
        
        res = analyze_technicals(ticker_data, spy_data_json=spy_data)
        assert res['outperforming'] is False

    def test_calculate_liquidity_gravity_bullish(self):
        # Bullish (Call) - check Ask walls
        assert calculate_liquidity_gravity(bid_size=100, ask_size=150, trade_direction="BULLISH") is True
        
        # Supply wall: Ask is >= 3x Bid and Ask >= 50
        assert calculate_liquidity_gravity(bid_size=100, ask_size=350, trade_direction="BULLISH") is False
        
        # Empty bid but ask >= 50
        assert calculate_liquidity_gravity(bid_size=0, ask_size=60, trade_direction="BULLISH") is False
        
        # Supply is 3x Bid, but Ask is < 50 (noise filter protects it)
        assert calculate_liquidity_gravity(bid_size=10, ask_size=40, trade_direction="BULLISH") is True

    def test_calculate_liquidity_gravity_bearish(self):
        # Bearish (Put) - check Bid walls
        assert calculate_liquidity_gravity(bid_size=150, ask_size=100, trade_direction="BEARISH") is True
        
        # Demand wall: Bid is >= 3x Ask and Bid >= 50
        assert calculate_liquidity_gravity(bid_size=350, ask_size=100, trade_direction="BEARISH") is False
        
        # Empty ask but bid >= 50
        assert calculate_liquidity_gravity(bid_size=60, ask_size=0, trade_direction="BEARISH") is False
        
        # Demand is 3x Ask, but Bid is < 50 (noise filter protects it)
        assert calculate_liquidity_gravity(bid_size=40, ask_size=10, trade_direction="BEARISH") is True
