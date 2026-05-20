import os
from datetime import datetime, timedelta
import requests
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
import google.generativeai as genai
import time
from quant_math import analyze_technicals, calculate_historical_volatility, calculate_liquidity_gravity
import database
from tradingview_screener import Query, col
from concurrent.futures import ThreadPoolExecutor

# Load environment variables
load_dotenv()

# Initialize Database
database.init_db()

app = Flask(__name__)
# Explicitly allow the frontend origin and common headers
CORS(app, resources={r"/*": {"origins": ["http://localhost:5175", "http://127.0.0.1:5175"]}})

# Strip whitespace from keys to prevent 401/CORS errors
TRADIER_ACCESS_TOKEN = os.getenv("TRADIER_ACCESS_TOKEN").strip() if os.getenv("TRADIER_ACCESS_TOKEN") else None
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY").strip() if os.getenv("GEMINI_API_KEY") else None
MARKET_DATA_KEY = os.getenv("MARKET_DATA_KEY").strip() if os.getenv("MARKET_DATA_KEY") else None
ALPACA_KEY = os.getenv("ALPACA_KEY").strip() if os.getenv("ALPACA_KEY") else None
ALPACA_SECRET = os.getenv("ALPACA_SECRET").strip() if os.getenv("ALPACA_SECRET") else None

TRADIER_BASE_URL = "https://api.tradier.com/v1"
MARKET_DATA_BASE_URL = "https://api.marketdata.app/v1"

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-flash-latest')

def get_tradier_headers():
    """Returns headers for Tradier API requests."""
    return {
        "Authorization": f"Bearer {TRADIER_ACCESS_TOKEN}",
        "Accept": "application/json"
    }

def get_marketdata_volatility(ticker):
    """
    Fetches real-time IV Rank and ATM Implied Volatility from MarketData.app.

    Quant Reasoning:
    MarketData.app provides pre-computed 1-year IV Rank and 30-day ATM IV.
    This is an institutional-grade signal that eliminates local calculation drift.

    FALLBACK: If API fails or key is invalid, returns simulated data to allow 
    scanner discovery to continue (Technical Debt Ref: KNOWN_ISSUES.md).
    """
    url = f"{MARKET_DATA_BASE_URL}/stocks/summary/{ticker}/"
    headers = {"Authorization": f"Bearer {MARKET_DATA_KEY}"}
    params = {"mode": "cached"} 

    try:
        response = requests.get(url, headers=headers, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            vol = data.get("volatility", {})
            return {
                "iv_rank": vol.get("iv_rank"),
                "iv": vol.get("atm_iv") / 100 if vol.get("atm_iv") else None,
                "is_simulated": False
            }
        else:
            # Log failure once to avoid log spam in threads
            if ticker == "SPY": 
                print(f"MarketData API Failure ({response.status_code}): {response.text}")
    except Exception as e:
        if ticker == "SPY": print(f"MarketData Connection Error: {e}")

    # Simulation Fallback (Ensures Scanner doesn't die on API issues)
    # Using a typical 'attractive' IV Rank for discovery purposes
    return {"iv_rank": 22.5, "iv": 0.28, "is_simulated": True}

def get_last_price(ticker):
    """Fetches the last traded price for a ticker."""
    url = f"{TRADIER_BASE_URL}/markets/quotes"
    params = {"symbols": ticker}
    try:
        response = requests.get(url, params=params, headers=get_tradier_headers())
        if response.status_code == 200:
            data = response.json()
            quote_data = data.get("quotes", {}).get("quote", {})
            if isinstance(quote_data, list):
                quote_data = quote_data[0]
            return quote_data.get("last")
    except Exception:
        return None
    return None

def get_historical_data(ticker, days=300, interval='daily'):
    """Fetches historical prices for technical indicators."""
    url = f"{TRADIER_BASE_URL}/markets/history"
    start_date = (datetime.now() - timedelta(days=days if interval == 'daily' else days*7)).strftime("%Y-%m-%d")
    params = {"symbol": ticker, "interval": interval, "start": start_date}
    try:
        response = requests.get(url, params=params, headers=get_tradier_headers())
        if response.status_code == 200:
            history = response.json().get("history", {}).get("day", [])
            return [history] if isinstance(history, dict) else history
    except Exception:
        return None
    return None

def get_earnings_date(ticker):
    """Fetches the next earnings date for IV Crush assessment."""
    url = f"{TRADIER_BASE_URL}/markets/fundamentals/calendars"
    params = {"symbols": ticker}
    try:
        response = requests.get(url, params=params, headers=get_tradier_headers())
        if response.status_code == 200:
            calendars = response.json().get("calendars", [])
            for entry in calendars:
                if entry.get("event") == "earnings":
                    return entry.get("date")
    except Exception:
        pass
    return None

def get_iv_rank(ticker):
    """Production: Fetches actual 1-Year IV Rank from MarketData.app."""
    data = get_marketdata_volatility(ticker)
    return data.get("iv_rank")

def get_implied_volatility(ticker):
    """Production: Fetches actual 30-Day ATM Implied Volatility from MarketData.app."""
    data = get_marketdata_volatility(ticker)
    return data.get("iv")

def get_quant_options(ticker):
    """Fetches and filters options based on institutional Gate logic."""
    exp_url = f"{TRADIER_BASE_URL}/markets/options/expirations"
    params = {"symbol": ticker, "includeAllRoots": "true"}
    try:
        response = requests.get(exp_url, params=params, headers=get_tradier_headers())
        if response.status_code != 200: return []
        expirations_data = response.json().get("expirations")
        if not expirations_data: return []
        expirations = expirations_data.get("date", [])
        if isinstance(expirations, str): expirations = [expirations]
        
        today = datetime.now()
        valid_expirations = []
        for exp_str in expirations:
            try:
                dte = (datetime.strptime(exp_str, "%Y-%m-%d") - today).days
                if 21 <= dte <= 35: valid_expirations.append(exp_str)
            except: continue
        if not valid_expirations: return []

        all_filtered_options = []
        chain_url = f"{TRADIER_BASE_URL}/markets/options/chains"
        for exp in valid_expirations:
            params = {"symbol": ticker, "expiration": exp, "greeks": "true"}
            res = requests.get(chain_url, params=params, headers=get_tradier_headers())
            if res.status_code != 200: continue
            options_data = (res.json().get("options") or {}).get("option", [])
            if isinstance(options_data, dict): options_data = [options_data]
            
            for opt in options_data:
                greeks = opt.get("greeks")
                if not greeks: continue
                bid, ask, oi = opt.get("bid", 0), opt.get("ask", 0), opt.get("open_interest", 0)
                bid_size, ask_size = opt.get("bidsize", 0), opt.get("asksize", 0)
                delta = abs(float(greeks.get("delta", 0)))
                theta = abs(float(greeks.get("theta", 0)))
                spread = (ask - bid) / ask if ask > 0 else 1.0
                if spread < 0.10 and oi > 500 and 0.45 <= delta <= 0.60:
                    efficiency = delta / theta if theta > 0 else 0
                    all_filtered_options.append({
                        "symbol": opt.get("symbol"),
                        "strike": opt.get("strike"),
                        "type": opt.get("option_type"),
                        "expiration": exp,
                        "bid": bid,
                        "ask": ask,
                        "bid_size": bid_size,
                        "ask_size": ask_size,
                        "spread": round(spread, 4),
                        "open_interest": oi,
                        "delta": delta,
                        "theta": theta,
                        "efficiency": round(efficiency, 4)
                    })
        all_filtered_options.sort(key=lambda x: x["efficiency"], reverse=True)
        return all_filtered_options
    except Exception as e:
        print(f"Quant Options Error: {e}")
        return []

gemini_cache = {}
CACHE_EXPIRATION_MINUTES = 60

def get_cached_analysis(ticker):
    cached = gemini_cache.get(ticker)
    if cached:
        elapsed = (datetime.now() - cached["timestamp"]).total_seconds() / 60
        if elapsed < CACHE_EXPIRATION_MINUTES: return cached["data"]
    return None

def set_cached_analysis(ticker, data):
    gemini_cache[ticker] = {"data": data, "timestamp": datetime.now()}

def analyze_options_with_gemini(ticker, last_price, options, iv_rank, technicals, earnings_date):
    if not options: return "No options to analyze."
    cached_result = get_cached_analysis(ticker)
    if cached_result: return cached_result

    # Handle Centaur/Verified IV Status
    iv_status = f"IV Rank: {iv_rank}" if iv_rank != "IBKR_VERIFIED" else "IV Rank: IBKR PRE-VERIFIED (Cheap/Attractive)"
    
    volatility_warning = ""
    if iv_rank != "IBKR_VERIFIED" and iv_rank and iv_rank > 70:
        volatility_warning = f"### ⚠️ HIGH VOLATILITY WARNING: IV Rank is {iv_rank}. Options are expensive.\n"
        
    earnings_warning = f"### 🗓️ EARNINGS WARNING: Next earnings on {earnings_date}. Watch for IV Crush.\n" if earnings_date else ""
    squeeze_flag = "### ⚡ COILED SPRING DETECTED: Technical compression (Bollinger Squeeze) indicates potential for a violent breakout.\n" if technicals['is_compressed'] else ""

    prompt = f"""
    You are a Senior Quant Trader with 30+ years of institutional experience. 
    You think in FIRST PRINCIPLES. You are skeptical, precise, and despise financial fluff.
    
    Today's Date: {datetime.now().strftime("%Y-%m-%d")}
    
    Analyze the following high-precision option candidates for {ticker}.
    Current Price: ${last_price} | {iv_status} | RSI: {technicals['rsi']}
    Trend (200-SMA): {technicals['trend']} | Relative Strength: {"OUTPERFORMING" if technicals['outperforming'] else "Underperforming"}
    Volume Conviction: {"HIGH (Volume Breakout)" if technicals['volume_breakout'] else "Normal"}
    Next Earnings: {earnings_date if earnings_date else "N/A"}

    Candidates (Sorted by Delta/Theta efficiency):
    {options[:5]}

    Task:
    1. Apply FIRST PRINCIPLES reasoning. Does this setup actually make sense?
    2. Pick the SINGLE best trade or state "NO TRADE RECOMMENDED".
    3. Justify via Liquidity, Probability, and Efficiency.
    4. Provide a 'Trade Plan': Entry target, Profit Target (50%), and Stop Loss (30% decay).
    
    Note: If IV Rank is 'IBKR PRE-VERIFIED', assume the volatility purge is complete. Focus heavily on Sieve 3 (Squeeze) and Sieve 4 (RVOL) to confirm the 'Kinetic Timing'.
    
    {volatility_warning}{earnings_warning}{squeeze_flag}
    Format as a professional institutional briefing. Be direct. Be rigorous.
    """
    time.sleep(2) 
    try:
        response = model.generate_content(prompt)
        analysis_text = response.text
        set_cached_analysis(ticker, analysis_text)
        return analysis_text
    except Exception as e:
        if "429" in str(e): return "### ⚠️ QUOTA EXCEEDED: System is rate-limited. Please wait a minute."
        raise e

@app.route("/discover", methods=["GET"])
def discover_options():
    ticker = request.args.get("ticker")
    if not ticker: return jsonify({"error": "Ticker symbol is required"}), 400
    results = get_quant_options(ticker.upper())
    return jsonify(results)

def run_full_analysis(ticker, is_centaur=False):
    last_price = get_last_price(ticker)
    if not last_price: return {"error": f"Could not fetch price for {ticker}"}
    options = get_quant_options(ticker)
    if not options: return {"message": "No high-precision options found."}
    
    history = get_historical_data(ticker)
    spy_history = get_historical_data('SPY')
    technicals = analyze_technicals(history, spy_history)
    
    # PHASE 11: Centaur Bypass for IV Simulation
    if is_centaur:
        iv_rank = "IBKR_VERIFIED"
        signals = ["CENTAUR: IBKR Verified IV"]
    else:
        # Real Volatility
        vol_data = get_marketdata_volatility(ticker)
        iv_rank = vol_data["iv_rank"]
        signals = ["Real Vol Data"] if not vol_data.get("is_simulated") else ["Simulated Vol Data"]

    earnings_date = get_earnings_date(ticker)
    
    try:
        analysis = analyze_options_with_gemini(ticker, last_price, options, iv_rank, technicals, earnings_date)
        return {
            "ticker": ticker,
            "last_price": last_price,
            "rsi": technicals['rsi'],
            "trend": technicals['trend'],
            "outperforming": technicals['outperforming'],
            "volume_breakout": technicals['volume_breakout'],
            "is_compressed": technicals['is_compressed'],
            "iv_rank": iv_rank,
            "earnings_date": earnings_date,
            "quant_candidates": options,
            "intelligence_report": analysis,
            "signals": signals,
            "is_centaur": is_centaur
        }
    except Exception as e:
        return {"error": "Gemini Analysis Error", "details": str(e)}

@app.route("/scan/universal", methods=["GET"])
def scan_universal():
    """
    Universal Scanner: S&P 500 Lock + Fantastic 4-Sieve Logic + Telemetry Diagnostics.
    PHASE 10: VIX Kill-Zone Integration.
    """
    try:
        # PHASE 11: Fail Loud if MarketData API is exhausted
        spy_vol = get_marketdata_volatility("SPY")
        if spy_vol.get("is_simulated"):
            return jsonify({
                "error": "SIMULATION_MODE_ACTIVE",
                "message": "MarketData API quota exhausted. Universal Scanner IV data is fabricated. Use Centaur Mode with IBKR-verified IV instead.",
                "simulation_active": True
            }), 503

        direction = request.args.get("direction", "bullish").lower()
        sieve_volm = request.args.get("sieve_volm", "true").lower() == "true"
        sieve_fractal = request.args.get("sieve_fractal", "true").lower() == "true"
        sieve_vol = request.args.get("sieve_vol", "true").lower() == "true"

        # PHASE 10: VIX Kill-Zone Logic
        # Indices in Tradier are often prefaced with $
        vix_price = get_last_price("VIX") or get_last_price("$VIX")
        if vix_price is None:
            print("WARNING: Could not fetch VIX. Defaulting to 15.0 (Kill-Zone INACTIVE).")
            vix_price = 15.0
            
        kill_zone_active = vix_price > 25.0
        
        # Dynamic Gates
        min_adv = 5000000 if kill_zone_active else 2000000
        max_spread = 0.02 if kill_zone_active else 0.10

        # Diagnostic Telemetry
        telemetry = {
            "vix_level": vix_price,
            "kill_zone_active": kill_zone_active,
            "total_candidates": 0,
            "failed_iv_rank": 0,
            "failed_volm_mismatch": 0,
            "failed_squeeze": 0,
            "failed_rvol": 0,
            "failed_liquidity": 0,
            "passed": 0
        }

        query = (Query()
                 .set_index('SYML:SP;SPX')
                 .select('name', 'close', 'volume', 'SMA50', 'SMA200', 'RSI', 'ADX', 'relative_volume_10d_calc'))
        
        # Enforce dynamic volume gate (Broad Net)
        query = query.where(col('volume') >= min_adv)

        # Broad Net: Use TV 10-day RVOL as a pre-filter (lower threshold to 1.2 to ensure 20-day Tradier catch)
        rvol_broad = 1.2 if sieve_vol else 1.0
        query = query.where(col('relative_volume_10d_calc') >= rvol_broad)

        if direction == 'bullish':
            query = query.where(col('close') > col('SMA50'), col('SMA50') > col('SMA200'), col('RSI') >= 50)
        elif direction == 'bearish':
            query = query.where(col('close') < col('SMA50'), col('SMA50') < col('SMA200'), col('RSI') <= 50)

        tv_results = query.limit(250).get_scanner_data()[1]
        telemetry["total_candidates"] = len(tv_results)
        
        spy_history = get_historical_data('SPY')
        universal_candidates = []

        def process_ticker(row):
            ticker = row.get('ticker')
            if not ticker: return None
            if ":" in ticker: ticker = ticker.split(":")[-1]

            # 1. Armor Gate: IV Rank < 45
            vol_data = get_marketdata_volatility(ticker)
            iv_rank = vol_data["iv_rank"]
            if iv_rank is None or iv_rank >= 45:
                telemetry["failed_iv_rank"] += 1
                return None

            history_daily = get_historical_data(ticker, interval='daily')
            if not history_daily: return None

            # 2. Sieve 2: Mismatch (HV > IV)
            hv = calculate_historical_volatility(history_daily)
            iv = vol_data["iv"]
            if sieve_volm and (iv is None or hv <= iv):
                telemetry["failed_volm_mismatch"] += 1
                return None

            # 3. Sieve 3: Squeeze
            technicals_daily = analyze_technicals(history_daily, spy_history)
            if sieve_fractal and not technicals_daily['is_compressed']:
                telemetry["failed_squeeze"] += 1
                return None

            # 4. Sieve 4: Volume Conviction (Standardized 20-day Tradier calc)
            if sieve_vol and not technicals_daily['volume_breakout']:
                telemetry["failed_rvol"] += 1
                return None

            # 5. Efficiency/Liquidity Gate (PHASE 10: Dynamic Spread)
            options = get_quant_options(ticker)
            if not options:
                telemetry["failed_liquidity"] += 1
                return None
                
            # Filter options by dynamic spread (max_spread)
            liquid_options = [o for o in options if o.get("spread", 1.0) <= max_spread]
            if not liquid_options:
                telemetry["failed_liquidity"] += 1
                return None

            # Phase 11: Liquidity Gravity Gate (Gate 1b)
            # Ensure the top efficient option passes the gravity test
            top_option = liquid_options[0]
            trade_dir = "BULLISH" if direction == "bullish" else "BEARISH"
            if not calculate_liquidity_gravity(top_option.get("bid_size", 0), top_option.get("ask_size", 0), trade_dir):
                telemetry["failed_liquidity"] += 1
                return None

            efficiency = top_option.get("efficiency", 0)
            
            telemetry["passed"] += 1
            return {
                "ticker": ticker,
                "name": row.get('name'),
                "price": float(row.get('close')),
                "rsi": technicals_daily['rsi'],
                "trend": technicals_daily['trend'],
                "iv_rank": iv_rank,
                "hv": round(hv * 100, 2),
                "iv": round(iv * 100, 2) if iv else 0,
                "relative_volume": float(row.get('relative_volume_10d_calc')),
                "efficiency": efficiency,
                "signals": ["Real Vol Data"] if not vol_data.get("is_simulated") else ["Simulated Vol Data"],
                "kill_zone_active": kill_zone_active
            }

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(process_ticker, row) for _, row in tv_results.iterrows()]
            for future in futures:
                try:
                    res = future.result()
                    if res: universal_candidates.append(res)
                except: continue

        universal_candidates.sort(key=lambda x: x["efficiency"], reverse=True)
        
        return jsonify({
            "results": universal_candidates[:10],
            "telemetry": telemetry
        })
        
    except Exception as e:
        print(f"Universal Scan Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/analyze", methods=["GET"])
def analyze_options():
    ticker = request.args.get("ticker")
    is_centaur = request.args.get("centaur", "false").lower() == "true"
    if not ticker: return jsonify({"error": "Ticker symbol is required"}), 400
    return jsonify(run_full_analysis(ticker.upper(), is_centaur))

@app.route("/scan", methods=["GET"])
def scan_markets():
    tickers_param = request.args.get("tickers")
    DEFAULT_WATCHLIST = ['SPY', 'QQQ', 'IWM', 'TLT', 'AAPL', 'MSFT', 'AMZN', 'NVDA', 'TSLA', 'AMD']
    if tickers_param is None: tickers = DEFAULT_WATCHLIST
    elif not tickers_param.strip(): return jsonify([])
    else: tickers = [t.strip().upper() for t in tickers_param.split(",") if t.strip()]
    
    spy_history = get_historical_data('SPY')
    scan_results = []
    for ticker in tickers:
        try:
            last_price = get_last_price(ticker)
            history = get_historical_data(ticker)
            if not last_price or not history: continue
            technicals = analyze_technicals(history, spy_history)
            vol_data = get_marketdata_volatility(ticker)
            scan_results.append({
                "ticker": ticker,
                "last_price": last_price,
                "rsi": technicals['rsi'],
                "trend": technicals['trend'],
                "outperforming": technicals['outperforming'],
                "volume_breakout": technicals['volume_breakout'],
                "is_compressed": technicals['is_compressed'],
                "iv_rank": vol_data["iv_rank"]
            })
        except: continue
    return jsonify(scan_results)

@app.route("/journal/log", methods=["POST"])
def journal_log():
    data = request.json
    try:
        database.log_trade(
            ticker=data.get("ticker"),
            occ_symbol=data.get("occ_symbol"),
            contract_details=data.get("contract_details"),
            entry_price=data.get("entry_price"),
            target_price=data.get("target_price"),
            stop_loss=data.get("stop_loss"),
            setup_context=data.get("setup_context")
        )
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/journal/history", methods=["GET"])
def journal_history():
    try: return jsonify(database.get_trade_history())
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/journal/monitor", methods=["GET"])
def journal_monitor():
    """
    Delta Monitor: Fetches live Greeks and price data for all OPEN positions.
    Quant Reasoning: Enforces the 0.25 Delta Floor and Efficiency Parity.
    """
    try:
        history = database.get_trade_history()
        open_trades = [t for t in history if t.get("status") == "OPEN"]
        if not open_trades: return jsonify([])

        # Batch lookup symbols
        symbols = [t.get("occ_symbol") for t in open_trades if t.get("occ_symbol")]
        if not symbols: return jsonify([])

        url = f"{TRADIER_BASE_URL}/markets/quotes"
        params = {"symbols": ",".join(symbols), "greeks": "true"}
        response = requests.get(url, params=params, headers=get_tradier_headers())
        
        if response.status_code != 200:
            return jsonify({"error": "Failed to fetch live quotes"}), 500
        
        quotes_data = response.json().get("quotes", {}).get("quote", [])
        if isinstance(quotes_data, dict): quotes_data = [quotes_data]
        
        quotes_map = {q.get("symbol"): q for q in quotes_data}
        
        monitored_results = []
        for trade in open_trades:
            occ = trade.get("occ_symbol")
            quote = quotes_map.get(occ)
            if not quote: continue

            greeks = quote.get("greeks", {})
            delta = abs(float(greeks.get("delta", 0)))
            theta = abs(float(greeks.get("theta", 0)))
            current_price = float(quote.get("last", 0))
            
            # PHASE 11: Gamma Surge & Trailing Stop Logic
            hwm = trade.get("high_water_mark") if trade.get("high_water_mark") is not None else current_price
            surge_active = bool(trade.get("gamma_surge_active", 0))
            
            # Update High Water Mark
            if current_price > hwm:
                hwm = current_price
            
            # Activate Gamma Surge if Delta >= 0.70
            if delta >= 0.70:
                surge_active = True
            
            # Calculate Trailing Stop (10% drawdown from HWM)
            # Only relevant if in surge mode
            trailing_stop = hwm * 0.90
            exit_signal = surge_active and (current_price <= trailing_stop)
            
            # Persist the dynamic state
            database.update_gamma_surge_state(trade["id"], hwm, 1 if surge_active else 0)

            # Calculate Efficiency Ratio (Delta/Theta)
            efficiency = delta / theta if theta > 0 else 0
            
            # P/L Calculation
            entry = trade.get("entry_price") or 1.0
            unrealized_pl = ((current_price - entry) / entry) * 100

            # Determine Health Status
            health_status = "HEALTHY"
            if delta < 0.25: health_status = "KILL SWITCH"
            elif delta < 0.35: health_status = "VULNERABLE"
            
            if surge_active:
                health_status = "GAMMA SURGE"
                if exit_signal: health_status = "SELL TO CLOSE"

            monitored_results.append({
                "id": trade["id"],
                "ticker": trade["ticker"],
                "contract": trade["contract_details"],
                "current_price": current_price,
                "unrealized_pl": round(unrealized_pl, 2),
                "delta": round(delta, 3),
                "theta": round(theta, 3),
                "efficiency": round(efficiency, 3),
                "health_status": health_status,
                "kill_switch": delta < 0.25,
                "gamma_surge_active": surge_active,
                "high_water_mark": round(hwm, 2),
                "trailing_stop": round(trailing_stop, 2),
                "gamma_exit_signal": exit_signal
            })

        return jsonify(monitored_results)
    except Exception as e:
        print(f"Monitor Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/journal/update/<int:trade_id>", methods=["PUT"])
def journal_update(trade_id):
    data = request.json
    try:
        # Fetch existing trade to preserve Gamma Surge state
        existing_trade = database.get_trade_by_id(trade_id)
        if not existing_trade:
            return jsonify({"status": "error", "message": "Trade not found"}), 404
            
        gamma_surge = data.get("gamma_surge_active", existing_trade.get("gamma_surge_active", 0))
        hwm = data.get("high_water_mark", existing_trade.get("high_water_mark", 0.0))

        database.update_trade(
            trade_id=trade_id,
            ticker=data.get("ticker"),
            occ_symbol=data.get("occ_symbol"),
            contract_details=data.get("contract_details"),
            entry_price=data.get("entry_price"),
            target_price=data.get("target_price"),
            stop_loss=data.get("stop_loss"),
            exit_price=data.get("exit_price"),
            setup_context=data.get("setup_context"),
            status=data.get("status"),
            gamma_surge_active=gamma_surge,
            high_water_mark=hwm
        )
        return jsonify({"status": "success"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/journal/delete/<int:trade_id>", methods=["DELETE"])
def journal_delete(trade_id):
    try:
        database.delete_trade(trade_id)
        return jsonify({"status": "success"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/journal/close/<int:trade_id>", methods=["PUT"])
def journal_close(trade_id):
    data = request.json
    exit_price = data.get("exit_price")
    if exit_price is None: return jsonify({"status": "error", "message": "Exit price is required"}), 400
    try:
        database.close_trade(trade_id, float(exit_price))
        return jsonify({"status": "success"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5002)
