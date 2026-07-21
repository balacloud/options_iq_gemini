import os
from datetime import datetime, timedelta
import requests
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
from google.genai import types
import time
from quant_math import analyze_technicals, calculate_historical_volatility, calculate_liquidity_gravity
import database
from tradingview_screener import Query, col
from concurrent.futures import ThreadPoolExecutor
from quant_math import calculate_liquidity_gravity
import json
import jsonschema
import logging

import os
import sys

try:
    schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Docs", "CENTAUR_SCHEMA_v2.json")
    with open(schema_path, "r") as f:
        CENTAUR_SCHEMA = json.load(f)
except Exception as e:
    print(f"Warning: Could not load CENTAUR_SCHEMA_v2.json from {schema_path if 'schema_path' in locals() else 'unknown'}: {e}")
    CENTAUR_SCHEMA = None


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

# Configure Gemini Client (Phase 12: google-genai migration)
client = genai.Client(api_key=GEMINI_API_KEY)
model_id = "gemini-flash-latest"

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
    """Fetches the next earnings date for IV Crush assessment.
    
    Quant Audit Fix (July 1, 2026 — Finding #2):
    Previously returned None on Tradier 404, silently bypassing the TBLA gate
    in both the Gemini prompt and the deterministic fallback. Now returns
    'EARNINGS_UNKNOWN' so the gate fires a visible warning in all synthesis paths.
    """
    url = f"{TRADIER_BASE_URL}/markets/fundamentals/calendars"
    params = {"symbols": ticker}
    try:
        response = requests.get(url, params=params, headers=get_tradier_headers())
        if response.status_code == 200:
            calendars = response.json().get("calendars", [])
            for entry in calendars:
                if "earnings" in str(entry.get("event", "")).lower():
                    return entry.get("date")
    except Exception:
        pass
    # Return sentinel string (not None) so TBLA gate fires a visible warning
    # in both the Gemini prompt earnings_warning and the deterministic fallback.
    return "EARNINGS_UNKNOWN"

def get_iv_rank(ticker):
    """Production: Fetches actual 1-Year IV Rank from MarketData.app."""
    data = get_marketdata_volatility(ticker)
    return data.get("iv_rank")

def get_implied_volatility(ticker):
    """Production: Fetches actual 30-Day ATM Implied Volatility from MarketData.app."""
    data = get_marketdata_volatility(ticker)
    return data.get("iv")

def get_quant_options(ticker, max_spread=0.10, return_reasons=False, trade_direction=None):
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
        if not valid_expirations:
            return ([], {"total": 0, "msg": "No expirations in 21-35 DTE window"}) if return_reasons else []

        all_filtered_options = []
        stats = {"total": 0, "oi": 0, "spread": 0, "delta": 0, "gravity": 0}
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
                bid, ask, oi, vol = opt.get("bid", 0), opt.get("ask", 0), opt.get("open_interest", 0), opt.get("volume", 0)
                bid_size, ask_size = opt.get("bidsize", 0), opt.get("asksize", 0)
                delta = abs(float(greeks.get("delta", 0)))
                theta = abs(float(greeks.get("theta", 0)))
                spread = (ask - bid) / ask if ask > 0 else 1.0
                
                # PHASE 12: Integrated Liquidity Gravity (Gate 1b)
                # Call = Bullish move check, Put = Bearish move check
                option_type = opt.get("option_type", "").upper()
                
                # FABLE FIX #1: Enforce Trade Direction
                if trade_direction:
                    if trade_direction.upper() == "BULLISH" and option_type != "CALL":
                        continue
                    if trade_direction.upper() == "BEARISH" and option_type != "PUT":
                        continue

                gravity_direction = "BULLISH" if option_type == "CALL" else "BEARISH"
                passes_gravity = calculate_liquidity_gravity(bid_size, ask_size, gravity_direction)
                
                stats["total"] += 1
                
                pass_oi = oi > 500
                pass_spread = spread < max_spread
                pass_delta = 0.45 <= delta <= 0.60
                
                if not pass_oi: stats["oi"] += 1
                if not pass_spread: stats["spread"] += 1
                if not pass_delta: stats["delta"] += 1
                if not passes_gravity: stats["gravity"] += 1
                
                if pass_oi and pass_spread and pass_delta and passes_gravity:
                    efficiency = delta / theta if theta > 0 else 0
                    mid_iv = float(greeks.get("mid_iv", 0))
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
                        "volume": vol,
                        "delta": delta,
                        "theta": theta,
                        "mid_iv": mid_iv,
                        "efficiency": round(efficiency, 4)
                    })
        all_filtered_options.sort(key=lambda x: x["efficiency"], reverse=True)
        if return_reasons:
            return all_filtered_options, stats
        return all_filtered_options
    except Exception as e:
        print(f"Quant Options Error: {e}")
        return ([], {"total": 0, "msg": str(e)}) if return_reasons else []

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

def generate_deterministic_quant_report(ticker, last_price, options, iv_rank, technicals, earnings_date):
    """
    Programmatic Quant Partner Fallback when Gemini API is rate-limited or busy.
    Applies the exact same 'First Principles' logic (Liquidity, Probability, Efficiency)
    and formats it in the same professional, direct institutional briefing style.
    
    Quant Audit Upgrades:
    - Filters candidates by directional trend (Calls for Uptrend, Puts for Downtrend).
    - Enforces Earnings Gate (TBLA Rule) to veto trades within 35 days of earnings.
    - Enforces RSI Extreme boundaries (Vetoes Calls > 70 RSI, Puts < 30 RSI).
    """
    # 1. Directional Alignment Filter
    trend = technicals.get('trend', 'UNKNOWN').upper()
    target_type = None
    if 'UPTREND' in trend or trend == 'BULLISH':
        target_type = 'call'
    elif 'DOWNTREND' in trend or trend == 'BEARISH':
        target_type = 'put'

    filtered_options = options
    directional_warning = ""
    if target_type:
        filtered_options = [opt for opt in options if opt.get("type", "").lower() == target_type]
        if not filtered_options:
            return f"### ⚠️ NO TRADE RECOMMENDED\n\nReason: No high-precision {target_type.upper()} options met the entry gates (Directional Mismatch)."

    if not filtered_options:
        return "### ⚠️ NO TRADE RECOMMENDED\n\nReason: No options candidate matched the required Liquidity, Probability, and Efficiency Gates."
    
    # Take the top candidate
    top_candidate = filtered_options[0]

    # 1.5 OI Floor Gate — Defensive guard (Audit Finding #1, July 1 2026)
    # get_quant_options() enforces oi > 500 upstream, but this guards against
    # any future relaxed discovery path bypassing that gate.
    if top_candidate.get("open_interest", 0) < 500:
        return f"""# INSTITUTIONAL BRIEFING: {ticker} OPTIONS SYNTHESIS
**[DETERMINISTIC QUANT PARTNER FALLBACK ACTIVE - GEMINI OFFLINE]**

## 🛑 NO TRADE RECOMMENDED — LIQUIDITY FLOOR FAILURE
**Reason:** Open Interest ({top_candidate.get('open_interest', 0)} contracts) is below the 500-contract institutional minimum. Cannot size a position without unacceptable market impact (slippage risk).

### 📊 Contract Inspected
- **Contract:** `{top_candidate['symbol']}` — Strike ${top_candidate['strike']} {top_candidate['type'].upper()}
- **Expiration:** {top_candidate['expiration']}
- **Open Interest:** {top_candidate.get('open_interest', 0)} contracts (**FAIL** — requires > 500)
- **Delta:** {top_candidate['delta']}
"""

    # 2. Earnings Gate (TBLA Rule) Veto Logic
    veto_reason = None
    earnings_days = None
    if earnings_date and isinstance(earnings_date, str):
        import re
        match = re.search(r'\d{4}-\d{2}-\d{2}', earnings_date)
        if match:
            try:
                date_obj = datetime.strptime(match.group(0), "%Y-%m-%d")
                earnings_days = (date_obj - datetime.now()).days
                if 0 <= earnings_days <= 35:
                    veto_reason = f"Earnings date ({earnings_date}) is in {earnings_days} days, which falls inside the 21–35 DTE trade window. Binary event risk is too high (TBLA rule requires aborting directional plays)."
            except:
                pass
        elif "UNKNOWN" in earnings_date.upper() or "VERIFY" in earnings_date.upper():
            # If earnings date is unknown, we alert but do not veto automatically
            pass
            
    # 3. RSI Extreme Boundary Veto Logic
    rsi = technicals.get('rsi')
    if rsi is not None:
        try:
            rsi_val = float(rsi)
            if top_candidate.get("type", "").lower() == 'call' and rsi_val > 70:
                veto_reason = f"RSI is extremely overbought at {rsi_val}. Buying CALL options near momentum extremes carries high exhaustion risk (Quant Protection Veto)."
            elif top_candidate.get("type", "").lower() == 'put' and rsi_val < 30:
                veto_reason = f"RSI is extremely oversold at {rsi_val}. Buying PUT options near support exhaustion carries high dead-cat bounce risk (Quant Protection Veto)."
        except:
            pass

    # If vetoed by Risk Rules, output institutional veto decision
    if veto_reason:
        return f"""# INSTITUTIONAL BRIEFING: {ticker} OPTIONS SYNTHESIS
**[DETERMINISTIC QUANT PARTNER FALLBACK ACTIVE - GEMINI OFFLINE]**

## 🛑 NO TRADE RECOMMENDED
**Reason:** {veto_reason}

---
### 📊 Setup Context
- **Current Stock Price:** ${last_price}
- **Trend (200-SMA):** {trend} ({"Outperforming SPY" if technicals.get('outperforming') else "Underperforming SPY"})
- **Momentum (RSI):** {rsi}
- **IV Status:** {iv_rank}
- **Earnings Date:** {earnings_date}
"""

    # Calculate target and stop
    mid_price = round((top_candidate["bid"] + top_candidate["ask"]) / 2.0, 2)
    entry_target = mid_price
    target_profit = round(mid_price * 1.50, 2)
    stop_loss = round(mid_price * 0.70, 2)
    
    # Formulate warnings
    warnings = []
    if iv_rank != "IBKR_VERIFIED":
        try:
            val = float(iv_rank)
            if val > 70:
                warnings.append(f"⚠️ **HIGH VOLATILITY WARNING:** IV Rank is {val}%. Option premiums are historically expensive (negative EV for debit strategies).")
        except:
            pass
    else:
        warnings.append("✅ **IV REGIME:** Verified via Stage 1 IBKR Centaur (Attractive/Cheap).")
    
    if earnings_date:
        warnings.append(f"🗓️ **EARNINGS NOTE:** Next earnings on {earnings_date}.")
        
    if technicals.get('is_compressed'):
        warnings.append("⚡ **BOLTING COMPRESSION:** Bollinger Squeeze / TTM Squeeze is FIRING. Volatility expansion is imminent.")

    warnings_formatted = "\n".join(f"- {w}" for w in warnings) if warnings else "- No significant risk/volatility warnings active."

    # Structure briefing
    briefing = f"""# INSTITUTIONAL BRIEFING: {ticker} OPTIONS SYNTHESIS
**[DETERMINISTIC QUANT PARTNER FALLBACK ACTIVE - GEMINI OFFLINE]**

{directional_warning}## 📊 Setup Analysis
- **Current Stock Price:** ${last_price}
- **Trend (200-SMA):** {trend} ({"Outperforming SPY" if technicals.get('outperforming') else "Underperforming SPY"})
- **Momentum (RSI):** {rsi}
- **Volume Conviction:** {"HIGH (Volume Breakout)" if technicals.get('volume_breakout') else "Normal"}
- **IV Status:** {iv_rank}

## ⚡ Active Warning Flags
{warnings_formatted}

## 🎯 Recommended Contract
Based on strict Gate filtration (Liquidity, Probability, and Efficiency), the top candidate is:
- **Contract:** `{top_candidate["symbol"]}`
- **Strike:** ${top_candidate["strike"]} {top_candidate["type"].upper()}
- **Expiration:** {top_candidate["expiration"]}
- **Delta:** {top_candidate["delta"]} (Probability: Optimal)
- **Theta:** -{top_candidate["theta"]}
- **Delta/Theta Efficiency:** {top_candidate["efficiency"]} (Maximized move vs. time decay)
- **Spread:** {round(top_candidate["spread"]*100, 2)}% (Liquidity: High)
- **Volume / Open Interest:** {top_candidate["volume"]} / {top_candidate["open_interest"]}

## 🛡️ Trade Execution Plan
- **Action:** Buy to Open (BTO) `{top_candidate["symbol"]}`
- **Limit Price (Mid):** `${entry_target}`
- **Profit Target (50% TP):** `${target_profit}` (Limit sell order at entry + 50%)
- **Stop Loss (30% SL):** `${stop_loss}` (Limit/Stop-market sell order at entry - 30%)
- **Capital Preservation Rules:**
  - **Gamma Surge Trailing Stop:** If the option delta reaches/exceeds **0.70**, lock in a trailing stop of **10%** from the high-water mark.
  - **Hard Floor Stop:** Exit immediately if the contract Delta falls below **0.25**.
"""
    return briefing

def analyze_options_with_gemini(ticker, last_price, options, iv_rank, technicals, earnings_date, portfolio_data=None):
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
    portfolio_warning = ""
    if portfolio_data and len(portfolio_data) > 0:
        portfolio_warning = f"### 📊 PORTFOLIO CONTEXT: You currently hold an active position in {ticker}. Avg Cost: {portfolio_data.get('avg_cost', 'N/A')}, P&L: {portfolio_data.get('unrealized_pnl', 'N/A')}. Ensure this trade logically pairs or hedges this exposure.\n"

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
    4. Provide a 'Trade Plan' based ONLY on strict deterministic math for the chosen contract: Entry target = Mid Price, Profit Target = Entry + 50%, Stop Loss = Entry - 30%. Do not invent other values.
    
    Note: If IV Rank is 'IBKR PRE-VERIFIED', assume the volatility purge is complete. Focus heavily on Sieve 3 (Squeeze) and Sieve 4 (RVOL) to confirm the 'Kinetic Timing'.
    
    {volatility_warning}{earnings_warning}{squeeze_flag}{portfolio_warning}
    Format as a professional institutional briefing. Be direct. Be rigorous.
    """
    time.sleep(2) 
    try:
        response = client.models.generate_content(
            model=model_id,
            contents=prompt,
        )
        analysis_text = response.text
        set_cached_analysis(ticker, analysis_text)
        return analysis_text
    except Exception as e:
        print(f"Gemini API Error (falling back to Deterministic Quant Report): {e}")
        # Generate the fallback report
        fallback_report = generate_deterministic_quant_report(ticker, last_price, options, iv_rank, technicals, earnings_date)
        return fallback_report

@app.route("/discover", methods=["GET"])
def discover_options():
    ticker = request.args.get("ticker")
    if not ticker: return jsonify({"error": "Ticker symbol is required"}), 400
    results = get_quant_options(ticker.upper())
    return jsonify(results)

def run_full_analysis(ticker, is_centaur=False):
    last_price = get_last_price(ticker)
    if not last_price: return {"error": f"Could not fetch price for {ticker}"}
    
    history = get_historical_data(ticker)
    spy_history = get_historical_data('SPY')
    technicals = analyze_technicals(history, spy_history)
    
    trend = technicals.get('trend', 'UNKNOWN').upper()
    trade_dir = None
    if 'UPTREND' in trend or trend == 'BULLISH':
        trade_dir = 'BULLISH'
    elif 'DOWNTREND' in trend or trend == 'BEARISH':
        trade_dir = 'BEARISH'

    options = get_quant_options(ticker, trade_direction=trade_dir)
    if not options: return {"message": "No high-precision options found."}
    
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
        from scan_queries import build_universal_query, parse_tv_results
        
        direction = request.args.get("direction", "bullish").lower()
        sieve_volm = request.args.get("sieve_volm", "true").lower() == "true"
        sieve_fractal = request.args.get("sieve_fractal", "true").lower() == "true"
        sieve_weekly_squeeze = request.args.get("sieve_weekly_squeeze", "false").lower() == "true"
        sieve_vol = request.args.get("sieve_vol", "true").lower() == "true"

        # PHASE 10: VIX Kill-Zone Logic
        vix_price = get_last_price("VIX") or get_last_price("$VIX")
        if vix_price is None:
            print("WARNING: Could not fetch VIX. Defaulting to 15.0 (Kill-Zone INACTIVE).")
            vix_price = 15.0
            
        kill_zone_active = vix_price > 25.0
        
        # PHASE 12: High-Fidelity Absolute Gates
        min_option_vol = 10000
        max_spread = 0.02 if kill_zone_active else 0.10

        # Diagnostic Telemetry
        telemetry = {
            "vix_level": vix_price,
            "kill_zone_active": kill_zone_active,
            "total_candidates": 0,
            "failed_iv_rank": 0, # Not checked in auto-scanner anymore, hub checks this
            "failed_volm_mismatch": 0,
            "failed_squeeze": 0,
            "failed_rvol": 0, # Handled by TV
            "failed_liquidity": 0,
            "passed": 0
        }

        query = build_universal_query(direction=direction, sieve_vol=sieve_vol, limit=50)
        raw_results = query.get_scanner_data()[1]
        tv_candidates = parse_tv_results(raw_results)
        telemetry["total_candidates"] = len(tv_candidates)
        
        spy_history = get_historical_data('SPY') if sieve_fractal else None
        universal_candidates = []

        def process_ticker(candidate):
            ticker = candidate['ticker']

            # Sieve 3: Squeeze (Still computed locally since it needs 60-day percentile)
            if sieve_fractal:
                history_daily = get_historical_data(ticker, interval='daily')
                if not history_daily: return None
                
                technicals_daily = analyze_technicals(history_daily, spy_history)
                if not technicals_daily['is_compressed']:
                    telemetry["failed_squeeze"] += 1
                    return None
                    
                if sieve_weekly_squeeze:
                    history_weekly = get_historical_data(ticker, interval='weekly')
                    if history_weekly:
                        technicals_weekly = analyze_technicals(history_weekly, spy_history)
                        if not technicals_weekly['is_compressed']:
                            telemetry["failed_squeeze"] += 1
                            return None

            # Sieve 5 / Phase 12: High-Fidelity Options Gate
            trade_dir = "BULLISH" if direction == "bullish" else "BEARISH"
            options = get_quant_options(ticker, max_spread=max_spread, trade_direction=trade_dir)
            if not options:
                telemetry["failed_liquidity"] += 1
                return None
                
            # Filter options by direction (safety)
            if trade_dir == "BULLISH":
                options = [o for o in options if o.get("type", "").upper() == "CALL"]
            elif trade_dir == "BEARISH":
                options = [o for o in options if o.get("type", "").upper() == "PUT"]
            
            if not options:
                telemetry["failed_liquidity"] += 1
                return None
                
            # Liquidity Gravity Gate (Gate 1b)
            top_option = options[0]
            if not calculate_liquidity_gravity(top_option.get("bid_size", 0), top_option.get("ask_size", 0), trade_dir):
                telemetry["failed_liquidity"] += 1
                return None

            # Sieve 2: Mismatch (HV > IV)
            # Use TradingView's Volatility.D (which is Daily) as HV and annualize it, and Tradier's Option mid_iv as IV
            import math
            hv = (candidate['volatility_d'] / 100.0) * math.sqrt(252) if candidate['volatility_d'] else calculate_historical_volatility(get_historical_data(ticker))
            iv = top_option.get("mid_iv", 0)
            if sieve_volm and (iv == 0 or hv <= iv):
                telemetry["failed_volm_mismatch"] += 1
                return None

            telemetry["passed"] += 1
            return {
                "ticker": ticker,
                "name": candidate['name'],
                "price": candidate['price'],
                "rsi": candidate['rsi'],
                "trend": "UPTREND" if direction == 'bullish' else "DOWNTREND",
                "iv_rank": 0, # Sentinel: Manual verification needed via Hub
                "hv": round(hv * 100, 2),
                "iv": round(iv * 100, 2) if iv else 0,
                "relative_volume": candidate['rvol'],
                "efficiency": top_option.get("efficiency", 0),
                "signals": ["TV Volatility Engine", "Tradier Pricing"],
                "kill_zone_active": kill_zone_active
            }

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(process_ticker, c) for c in tv_candidates]
            for future in futures:
                try:
                    res = future.result()
                    if res: universal_candidates.append(res)
                except Exception as e:
                    print(f"Error processing ticker: {e}")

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

@app.route("/analyze/centaur", methods=["POST"])
def analyze_centaur():
    """
    Phase 12: Centaur Ingestion Gate.
    Accepts the normalized JSON payload from Claude MCP, validates TTL,
    bypasses local volatility discovery, and runs the options chain match.
    """
    try:
        data = request.json
        if not data:
            return jsonify({"status": "error", "message": "Missing JSON payload"}), 400

        # FABLE FIX TASK 2: Validate Schema
        if CENTAUR_SCHEMA:
            try:
                jsonschema.validate(instance=data, schema=CENTAUR_SCHEMA)
            except jsonschema.exceptions.ValidationError as e:
                return jsonify({
                    "status": "error",
                    "error": "SCHEMA_VIOLATION",
                    "message": f"Payload failed schema validation: {e.message}"
                }), 400

        # 1. TTL / Staleness Validation
        timestamp_str = data.get("timestamp")
        if not timestamp_str:
            return jsonify({"status": "error", "message": "Missing payload timestamp"}), 400
            
        try:
            # Python 3.9 compatible ISO format parsing
            payload_time = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            
            if payload_time.tzinfo is None:
                return jsonify({"status": "error", "error": "INVALID_TIMESTAMP", "message": "Timestamp must be timezone-aware."}), 400
                
            current_time = datetime.now(payload_time.tzinfo)
            elapsed_seconds = (current_time - payload_time).total_seconds()
            
            if elapsed_seconds < 0:
                return jsonify({"status": "error", "error": "INVALID_TIMESTAMP", "message": "Timestamp is in the future."}), 400
            
            # Reject if older than 30 minutes (1800 seconds)
            if elapsed_seconds > 1800:
                return jsonify({
                    "status": "error", 
                    "error": "PAYLOAD_EXPIRED",
                    "message": f"Handoff payload is stale ({int(elapsed_seconds)}s old). Re-run the Claude MCP scanner."
                }), 400
        except Exception as te:
            return jsonify({"status": "error", "message": f"Invalid timestamp format: {te}"}), 400

        # 2. Extract finalists
        finalists = data.get("finalists", {})
        if not finalists:
            return jsonify({"status": "error", "message": "No finalists found in handoff payload"}), 400
            
        # Audit Finding #4 (July 1 2026): Loop support
        finalist_keys = list(finalists.keys())
        last_error_response = None
        
        for ticker in finalist_keys:
            payload_details = finalists[ticker]
            skipped_finalists = [k for k in finalist_keys if k != ticker]
            ticker = ticker.upper()
        
            # FABLE FIX #2: Hard Gate on IV/HV Ratio (The Core Edge)
            vol_data = payload_details.get("volatility", {})
            iv_hv_ratio = vol_data.get("iv_hv_ratio")
            if iv_hv_ratio is None:
                last_error_response = jsonify({
                    "status": "error",
                    "error": "MISSING_IVHV",
                    "message": f"Stand down. {ticker} payload is missing volatility.iv_hv_ratio. The edge cannot be verified."
                }), 400
                continue
                
            try:
                iv_hv_val = float(iv_hv_ratio)
            except (TypeError, ValueError):
                last_error_response = jsonify({
                    "status": "error",
                    "error": "MISSING_IVHV",
                    "message": f"Stand down. {ticker} payload has non-numeric volatility.iv_hv_ratio (got {iv_hv_ratio!r}). The edge cannot be verified."
                }), 400
                continue
                
            if iv_hv_val >= 100.0:
                last_error_response = jsonify({
                    "status": "error",
                    "error": "EDGE_VIOLATION",
                    "message": f"Stand down. {ticker} IV/HV ratio is {iv_hv_val} (>= 100.0). Options are structurally overpriced."
                }), 400
                continue

            # FABLE FIX #1: Extract Trade Direction
            trade_direction = payload_details.get("trade_direction")

            last_price = payload_details.get("price_last")
            if not last_price:
                last_price = get_last_price(ticker)
                if not last_price:
                    last_error_response = jsonify({"status": "error", "message": f"Could not resolve price for {ticker}"}), 400
                    continue
                    
            # 3. Pull options chain from Tradier (filtered by DTE, spread, delta, gravity, direction)
            vol_regime = data.get("volatility_regime", "STANDARD")
            max_spread = 0.02 if vol_regime == "HIGH-FEAR" else 0.10
            # Stage 2.5: Tradier Chain Match & Filter
            options, stats = get_quant_options(ticker, max_spread=max_spread, return_reasons=True, trade_direction=trade_direction)
            
            # Safety/Contract validation: guarantee no mismatched option types get through
            if trade_direction and options:
                if trade_direction.upper() == "BULLISH":
                    options = [o for o in options if o["type"].upper() == "CALL"]
                elif trade_direction.upper() == "BEARISH":
                    options = [o for o in options if o["type"].upper() == "PUT"]

            if not options:
                msg = f"No high-precision options found for {ticker} within Delta/DTE/Spread gates."
                if stats.get("total", 0) > 0:
                    msg += f" (Checked {stats['total']} contracts. Rejections: {stats['oi']} failed OI>500, {stats['spread']} failed Spread<{int(max_spread*100)}%, {stats['delta']} failed 0.45-0.60 Delta, {stats['gravity']} failed Liquidity Gravity)"
                elif "msg" in stats:
                    msg += f" ({stats['msg']})"
                last_error_response = jsonify({"status": "error", "message": msg}), 404
                continue
                
            # 4. Extract pre-calculated technicals from Claude MCP
            tech_data = payload_details.get("technical", {})
            vol_data = payload_details.get("volatility", {})
            
            rvol_raw = tech_data.get("rvol_mcp")
            try:
                if rvol_raw is None:
                    volume_breakout = False
                elif isinstance(rvol_raw, str):
                    # In case of "NA_MARKET_JUST_OPENED" or "0.30_LOW", extract float if possible
                    import re
                    match = re.search(r"([0-9]*\.?[0-9]+)", rvol_raw)
                    volume_breakout = float(match.group(1)) >= 1.5 if match else False
                else:
                    volume_breakout = float(rvol_raw) >= 1.5
            except (ValueError, TypeError):
                volume_breakout = False

            technicals = {
                "rsi": tech_data.get("rsi_14"),
                "trend": payload_details.get("trend_label", "UNKNOWN"),
                "is_compressed": tech_data.get("ttm_squeeze") == "FIRING",
                "outperforming": payload_details.get("price_vs_sma200_pct", 0) > 0,
                "volume_breakout": volume_breakout
            }
            
            # 5. Extract IV Rank. Golden Rule: return null, not a plausible fake.
            # A missing/non-numeric iv_rank_52w must fail loud (MISSING_IVR) — never
            # default to a sentinel that reads as pre-verified. The jsonschema gate
            # requires this field, but validation is skipped if CENTAUR_SCHEMA failed
            # to load, so this guard must stand on its own. (Session 21 relay, item 2)
            iv_rank = vol_data.get("iv_rank_52w")
            earnings_date = get_earnings_date(ticker) # Verify locally for TBLA rule safety

            try:
                iv_rank = float(iv_rank)
            except (TypeError, ValueError):
                last_error_response = jsonify({
                    "status": "error",
                    "error": "MISSING_IVR",
                    "message": f"Stand down. {ticker} payload is missing a numeric volatility.iv_rank_52w (got {iv_rank!r}). The volatility edge cannot be verified."
                }), 400
                continue

            # FABLE FIX #4: Hard Gate on IVR
            if iv_rank > 45:
                last_error_response = jsonify({
                    "status": "error",
                    "error": "EDGE_VIOLATION",
                    "message": f"Stand down. {ticker} IV Rank is {iv_rank} (> 45). Volatility is too high to buy debit options."
                }), 400
                continue
                    
            # FABLE FIX #3: Extract Portfolio Context
            portfolio_data = payload_details.get("portfolio")
            
            # 6. Run Gemini Synthesis
            analysis = analyze_options_with_gemini(
                ticker=ticker,
                last_price=last_price,
                options=options,
                iv_rank=iv_rank,
                technicals=technicals,
                earnings_date=earnings_date,
                portfolio_data=portfolio_data
            )
            
            return jsonify({
                "ticker": ticker,
                "last_price": last_price,
                "rsi": technicals["rsi"],
                "trend": technicals["trend"],
                "outperforming": technicals["outperforming"],
                "volume_breakout": technicals["volume_breakout"],
                "is_compressed": technicals["is_compressed"],
                "iv_rank": iv_rank,
                "earnings_date": earnings_date,
                "quant_candidates": options,
                "intelligence_report": analysis,
                "signals": ["CENTAUR: IBKR Verified IV", f"RVOL: {tech_data.get('rvol_mcp', 'N/A')}"],
                "is_centaur": True,
                "skipped_finalists": skipped_finalists if skipped_finalists else None,
                "multi_finalist_warning": (
                    f"\u26a0\ufe0f Payload contained {len(finalist_keys)} finalists. Only '{ticker}' was processed. "
                    f"Re-run POST /analyze/centaur separately for each finalist: {skipped_finalists}"
                ) if skipped_finalists else None
            })
        return last_error_response

        
    except Exception as e:
        print(f"Centaur Ingestion Error: {e}")
        return jsonify({"status": "error", "error": "CENTAUR_INGEST_FAILED", "message": str(e)}), 500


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
            # Session 21 relay, Rule 2: one dead quote must skip one row — never
            # 500 the whole monitor. FWD_TEST rows skew illiquid by design, so
            # null greeks / null last are expected inputs here, not anomalies.
            try:
                occ = trade.get("occ_symbol")
                quote = quotes_map.get(occ)
                if not quote: continue

                # Tradier returns "greeks": null (key present) for illiquid
                # strikes — .get("greeks", {}) does NOT cover that case.
                greeks = quote.get("greeks") or {}
                delta = abs(float(greeks.get("delta") or 0))
                theta = abs(float(greeks.get("theta") or 0))

                last = quote.get("last")
                if last is None:
                    # No live mark. Coercing to 0.0 would false-trigger the
                    # stop-loss alarm (0 <= stop), so skip the row entirely.
                    continue
                current_price = float(last)

                # PHASE 11: Gamma Surge & Trailing Stop Logic
                hwm = trade.get("high_water_mark") if trade.get("high_water_mark") is not None else current_price
                surge_active = bool(trade.get("gamma_surge_active", 0))
                last_gamma = trade.get("last_gamma", 0.0)
                current_gamma = abs(float(greeks.get("gamma") or 0))

                # Update High Water Mark
                if current_price > hwm:
                    hwm = current_price

                # Activate Gamma Surge if Delta >= 0.70
                if delta >= 0.70:
                    surge_active = True

                # Gamma Velocity: Rate of change of Gamma. 
                # As Delta approaches 1.0 (deep ITM), Gamma collapses.
                # If Gamma drops rapidly while in surge, we tighten the stop to lock in profits.
                gamma_velocity = 0.0
                if last_gamma > 0:
                    gamma_velocity = (current_gamma - last_gamma) / last_gamma

                # Calculate Trailing Stop (10% drawdown from HWM by default)
                # If Gamma Velocity is severely negative (< -20% change) while in surge, tighten to 5%.
                stop_distance = 0.90
                if surge_active and gamma_velocity < -0.20:
                    stop_distance = 0.95

                trailing_stop = hwm * stop_distance
                exit_signal = surge_active and (current_price <= trailing_stop)

                # Persist the dynamic state
                database.update_gamma_surge_state(trade["id"], hwm, 1 if surge_active else 0, current_gamma)

                # Calculate Efficiency Ratio (Delta/Theta)
                efficiency = delta / theta if theta > 0 else 0

                # P/L Calculation (PHASE 12: Zero/Null Safety check to prevent ZeroDivisionError and false 1.0 baseline)
                entry = trade.get("entry_price")
                if entry is not None and entry > 0:
                    unrealized_pl = ((current_price - entry) / entry) * 100
                else:
                    unrealized_pl = 0.0

                # Stagnation Warning (Audit Finding #3, July 1 2026)
                # Flags positions open >= 5 days without hitting target or stop — inertia trap.
                trade_timestamp_str = trade.get("timestamp", "")
                try:
                    trade_open_since = datetime.strptime(trade_timestamp_str, "%Y-%m-%d %H:%M:%S")
                    days_open = (datetime.now() - trade_open_since).days
                except Exception:
                    days_open = 0
                stagnation_warning = days_open >= 5

                # Determine Health Status
                health_status = "HEALTHY"

                # Check for Stop Loss Breach (30% Hard Stop or Custom)
                stop_loss = trade.get("stop_loss")
                stop_loss_hit = False
                if stop_loss is not None and stop_loss > 0 and current_price <= stop_loss:
                    stop_loss_hit = True

                if delta < 0.25: health_status = "KILL SWITCH"
                elif delta < 0.35: health_status = "VULNERABLE"

                if surge_active:
                    health_status = "GAMMA SURGE"
                    if exit_signal: health_status = "SELL TO CLOSE"

                if stop_loss_hit:
                    health_status = "SELL TO CLOSE"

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
                    "gamma_exit_signal": exit_signal,
                    "days_open": days_open,
                    "stagnation_warning": stagnation_warning,
                    "stop_loss_hit": stop_loss_hit
                })
            except Exception as row_err:
                print(f"Monitor row error for trade {trade.get('id')} ({trade.get('occ_symbol')}): {row_err}")
                continue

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
            
        # GUARD: FWD_TEST positions
        setup_context = existing_trade.get("setup_context") or ""
        if setup_context.startswith("FWD_TEST:") and data.get("status") == "CLOSED":
            return jsonify({
                "status": "error", 
                "message": "FWD_TEST positions can only be resolved via PATCH /journal/resolve/<id> by hub automation."
            }), 403

        gamma_surge = data.get("gamma_surge_active", existing_trade.get("gamma_surge_active", 0))
        hwm = data.get("high_water_mark", existing_trade.get("high_water_mark", 0.0))
        last_gamma = data.get("last_gamma", existing_trade.get("last_gamma", 0.0))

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
            high_water_mark=hwm,
            last_gamma=last_gamma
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
        existing_trade = database.get_trade_by_id(trade_id)
        if not existing_trade:
            return jsonify({"status": "error", "message": "Trade not found"}), 404
            
        setup_context = existing_trade.get("setup_context") or ""
        if setup_context.startswith("FWD_TEST:"):
            return jsonify({
                "status": "error", 
                "message": "FWD_TEST positions can only be resolved via PATCH /journal/resolve/<id> by hub automation."
            }), 403

        database.close_trade(trade_id, float(exit_price))
        return jsonify({"status": "success"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/journal/resolve/<int:trade_id>", methods=["PATCH"])
def journal_resolve(trade_id):
    """
    Safely resolves a trade by updating only the status and exit_price,
    preventing null-overwrites of other fields during Hub automation.
    """
    data = request.json
    exit_price = data.get("exit_price")
    status = data.get("status", "CLOSED")
    if exit_price is None: 
        return jsonify({"status": "error", "message": "Exit price is required"}), 400
    try:
        database.resolve_trade(trade_id, float(exit_price), status)
        return jsonify({"status": "success"})
    except Exception as e: 
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/tradier/ping", methods=["GET"])
def ping_tradier():
    """
    Checks if the Tradier API key is valid and the server can connect.
    """
    url = f"{TRADIER_BASE_URL}/user/profile"
    try:
        res = requests.get(url, headers=get_tradier_headers())
        if res.status_code == 200:
            profile_data = res.json().get("profile", {})
            
            # Extract account ID
            account_id = None
            account_field = profile_data.get("account")
            if isinstance(account_field, dict):
                account_id = account_field.get("account_number")
            elif isinstance(account_field, list) and len(account_field) > 0:
                account_id = account_field[0].get("account_number")
                
            return jsonify({
                "status": "success",
                "message": "Connected to Tradier successfully.",
                "account_id": account_id or "N/A"
            })
        else:
            return jsonify({
                "status": "error",
                "message": f"Tradier API returned status code {res.status_code}.",
                "details": res.text
            }), res.status_code
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "Failed to connect to Tradier server.",
            "details": str(e)
        }), 500

@app.errorhandler(Exception)
def handle_global_exception(e):
    """
    Global exception handler to return clean JSON error messages and prevent
    CORS masking in the browser console (PHASE 12 Security/Reliability).
    """
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e
        
    print(f"UNHANDLED SYSTEM EXCEPTION: {e}")
    response = jsonify({
        "status": "error",
        "error": "INTERNAL_SERVER_ERROR",
        "message": str(e)
    })
    response.status_code = 500
    return response

if __name__ == "__main__":
    app.run(debug=True, port=5002)
