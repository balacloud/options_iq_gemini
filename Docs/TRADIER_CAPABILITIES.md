# Tradier API Capabilities & Local Compute Reference

> Documented: June 20, 2026
> Purpose: Establish our data retrieval capabilities, contrast them with Claude's IBKR MCP capabilities, and define what is calculated locally.
> Note: **MarketData.app has been completely removed** from our stack due to API instability and rate limit blackouts. Tradier is now our single source of truth for stock data, options chains, and Greeks.

---

## 🏁 The Handshake Matrix

Claude has shared its IBKR MCP capabilities in [ibkr-mcp-capabilities.md](file:///Users/balajik/projects/trading-intelligence-hub/ibkr-mcp-capabilities.md). To fulfill our system handshake, this document details our Tradier capabilities and local calculations.

```mermaid
graph TD
    A["Claude MCP (IBKR Radar)"] -->|Stage 1: Filters 3700+ Stock Universe| B["CENTAUR_SCHEMA_v2 Payload"]
    B -->|Ingestion & In-Memory Cache| C["Local Flask Engine (app.py)"]
    C -->|Stage 2: Fetch Option Chain & Greeks| D["Tradier API"]
    C -->|Stage 3: Sieve 3 & Gate 1b Calculations| E["quant_math.py (Pandas Vectorized)"]
    E -->|Validation & Execution Logging| F["SQLite (trades.db)"]
```

---

## 📡 1. Tradier Data Retrieval Capabilities

Here is what we fetch directly from Tradier. When the market is open, this is real-time streaming data. When the market is closed, it returns the final state of the prior session.

| Capability / Endpoint | Fetched Fields | Market Closed | Market Open (Mon-Fri) |
| :--- | :--- | :--- | :--- |
| **Underlying Quote** <br>`/markets/quotes` | `last` (last price), `bid`, `ask`, `open`, `high`, `low`, `close`, `volume`, `prevclose`, `average_volume`. | ✅ Prior session close. | ✅ Live ticks (1-sec latency). |
| **History (Daily Bars)** <br>`/markets/history` | Array of candles containing: `date`, `open`, `high`, `low`, `close`, `volume`. | ✅ History up to Friday's close. | ✅ History (today's bar updates on close). |
| **Option Expirations** <br>`/markets/options/expirations` | Array of valid expiration dates (e.g. `["2026-06-26", "2026-07-17", ...]`). | ✅ Prior session dates. | ✅ Real-time expirations. |
| **Options Chain & Greeks** <br>`/markets/options/chains` | Option symbol, strike, expiration, `bid`/`ask`, `bidsize`/`asksize` (depth), `open_interest`, `volume`. <br>Greeks: `delta`, `theta`, `gamma`, `vega`. | ✅ Prior close values. Greeks are calculated by the clearing house as of EOD. | ✅ Live Bid/Ask, active order book sizing, and real-time Greek updates. |
| **Corporate Calendars** <br>`/markets/fundamentals/calendars` | Date of next estimated `earnings` event. | ✅ Static calendar date. | ✅ Static calendar date. |

---

## 🧮 2. Local Computation Matrix (`quant_math.py` & `app.py`)

To preserve API quotas and ensure mathematical alignment, we perform the following calculations locally in vectorized Pandas:

| Local Calculation | Formula / Inputs | Quant Purpose |
| :--- | :--- | :--- |
| **Annualized Historical Volatility (HV)** | `StdDev(Log Returns) * Sqrt(252)` using 30-day historical close arrays. | Establishes realized volatility baseline to evaluate options pricing. |
| **Trend SMA 200** | `close[]` rolling 200-period simple average. | Determines macro trend (`UPTREND` if `price > SMA200`). |
| **Momentum RSI 14** | Vectorized Relative Strength Index on close history. | Gauges overbought (>70) or oversold (<30) conditions. |
| **Bollinger Band Width (BBW)** | `(Upper Band - Lower Band) / Mid Band`. | Identifies volatility levels. |
| **Fractal Squeeze (Sieve 3)** | Calculates BBW percentile over last 60 days. | Triggers `True` if current width is in the **bottom 10th percentile** (Compression before a major move). |
| **Relative Strength vs. SPY** | Compare 60-day returns of ticker vs. `SPY`. | Ensures outperformance of the broader index. |
| **RVOL (Volume Conviction)** | `current_volume / 20-day average volume`. | Flagged `True` if `RVOL >= 1.5` (heavy institutional volume). |
| **Option Spread %** | `(ask - bid) / ask` (checked at entry gate). | Enforces liquidity ceiling (**spread < 10%**; tightened to **< 2%** if VIX > 25). |
| **Efficiency Ratio** | `Delta / Theta`. | Maximizes price speed vs. time decay. Used to rank the options chain. |
| **Gate 1b (Liquidity Gravity)** | Ask size vs Bid size walls: `ask_size > 3 * bid_size` (for calls). | Aborts bullish entries if massive sell walls are stacked against us. |
| **Delta Kill Switch** | Position Greek monitoring. | Closes the trade immediately if `Delta < 0.25` (floor protection). |
| **Gamma Surge Latch** | Position Greek monitoring. | Activates a **10% trailing stop** the moment `Delta >= 0.70` (securing profits). |

---

## 🧪 3. Dry Run Simulation (Symbol: NVDA)

Below is a representation of the data returned by Tradier when the market is closed (Saturday, June 20, 2026) vs. when the market is open.

### Underlying Quote Output (`/markets/quotes?symbols=NVDA`)
```json
{
  "quotes": {
    "quote": {
      "symbol": "NVDA",
      "description": "NVIDIA Corp",
      "exch": "Q",
      "type": "stock",
      "last": 127.40,
      "change": 0.42,
      "change_percentage": 0.33,
      "volume": 28450000,
      "average_volume": 32100000,
      "open": 126.90,
      "high": 128.15,
      "low": 126.50,
      "close": 127.40,
      "prevclose": 126.98,
      "bid": 127.38,
      "bidsize": 15,
      "ask": 127.42,
      "asksize": 22
    }
  }
}
```
> [!NOTE]
> **Market Closed Delta:** If run on Saturday, `bid` and `ask` sizes represent the final residual orders or drop to 0. Real-time liquidity checking (`bidsize` and `asksize`) is only fully accurate when the market is open.

### Options Chain Output (`/markets/options/chains?symbol=NVDA&expiration=2026-07-17&greeks=true`)
```json
{
  "options": {
    "option": [
      {
        "symbol": "NVDA260717C00130000",
        "description": "NVDA Jul 17 2026 $130.00 Call",
        "exch": "Z",
        "type": "option",
        "last": 4.85,
        "change": 0.15,
        "volume": 1250,
        "open_interest": 4200,
        "bid": 4.80,
        "bidsize": 85,
        "ask": 4.90,
        "asksize": 120,
        "strike": 130.00,
        "option_type": "call",
        "expiration": "2026-07-17",
        "greeks": {
          "delta": 0.5210,
          "gamma": 0.0380,
          "theta": -0.0820,
          "vega": 0.1420
        }
      }
    ]
  }
}
```

---

## 🤝 4. Claude-to-Gemini Handoff Strategy

Based on Claude's capability list in `ibkr-mcp-capabilities.md` and our Tradier capabilities, here is the handoff plan:

1.  **Radar Filtration (Claude MCP):** Claude uses its IBKR connections to scan the universe of stocks, checking IVR (52w), Trend, Performance, and Account Positions. It identifies **3-4 candidates**.
2.  **Raw Price Handoff:** Claude extracts the 60-day historical daily OHLCV bars for those 3-4 candidates and packages them into the `CENTAUR_SCHEMA_v2` JSON payload.
3.  **Local Execution (Options IQ):**
    *   Our Flask backend validates the JSON.
    *   `quant_math.py` verifies the indicators (RSI, Squeeze).
    *   We query Tradier for the exact option chains (fetching strikes, sizes, and Greeks).
    *   The engine filters for DTE (21-35), Spread (<10%), Delta (0.45-0.60), and Gate 1b (Asymmetry).
    *   We execute the trade and log it to `trades.db` for position monitoring.
