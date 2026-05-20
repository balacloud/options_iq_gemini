# Project: Options IQ Gemini
**Goal:** A high-precision, first-principles options discovery engine.

## Core Architecture
- **Backend:** Python / Flask (Port 5002)
- **Frontend:** React + Vite + Tailwind CSS (Port 5175)
- **Data Source:** Tradier API (Live/Paper)
- **Intelligence:** Gemini 1.5 Flash (via `gemini-flash-latest` alias)
- **Execution Model:** "Junior Analyst → Senior Partner" (Math-driven Leads → LLM-driven Synthesis).
- **Verification:** "Quant Truth" Audit Framework (SOP for alignment verification).
- **Resilience:** Fail-Safe Simulation Fallback for volatile API dependencies.

## Trading Philosophy (First Principles)
- **Focus:** Single-legged directional plays (Calls/Puts).
- **Time Horizon:** 21 to 35 Days to Expiration (DTE).
- **The "Gate" Logic:** 
    1. **Liquidity First:** Bid/Ask spread < 10% (Tighter 2% if VIX > 25). Open Interest > 500.
    2. **Probability Second:** Target Delta between 0.45 and 0.60. (0.25 Hard Exit Floor).
    3. **Efficiency Third:** Rank by Delta/Theta ratio (Maximize move vs. Minimize decay).
- **The "Fantastic 4-Sieve" (Universal Scanner):**
    1. **Liquidity Lock:** Daily Volume >= 2,000,000 shares (5,000,000 if VIX > 25).
    2. **Volatility Mismatch:** Historical Volatility (HV) > Implied Volatility (IV).
    3. **Fractal Squeeze:** Mandatory Daily Squeeze + optional Weekly Squeeze confirmation.
    4. **The Footprint:** Relative Volume (RVOL) >= 1.5.

## Intelligence Persona
The Gemini Intelligence layer must adopt the persona of a **Senior Quant Trader with 30+ years of institutional experience**. 
- **Tone:** Professional, direct, and data-driven. No fluff or generic financial advice.
- **Reasoning:** Must always employ **First Principles**. Every recommendation must be justified by the core "Gate" logic (Liquidity, Probability, Efficiency).
- **Skepticism:** High. The persona should actively look for reasons *not* to take a trade (e.g., high IV, low OI, poor Delta/Theta ratio) before confirming a setup.
## API Endpoints
- `GET /scan?tickers=S1,S2,S3`: **Lightweight Watchlist Scan**. (No Gemini Call).
- `GET /scan/universal`: **Automated S&P 500 Scanner**. Multi-stage "Fantastic 4-Sieve" logic. Includes **VIX Kill-Zone** and **Liquidity Gravity (Gate 1b)** depth verification.
- `GET /analyze?ticker=SYMBOL&centaur=true`: **Detailed Synthesis**. Calls Gemini for full Trade Plan. Supports **Centaur Handoff** to bypass IV simulation.
- `GET /journal/history`: Returns full history of logged paper trades.
- `GET /journal/monitor`: **Institutional Delta Monitor**. Tracks live Greeks, Efficiency Parity, and enforces **Gamma Surge Trailing Stops**.
- `PUT /journal/update/<id>`: Updates an existing journal entry.
- `DELETE /journal/delete/<id>`: Removes a journal entry.
- `PUT /journal/close/<id>`: Closes an open position and records final P/L.

## Quota Management (Gemini Free Tier)
To ensure the system stays within the Gemini 1.5 Flash free quota:
- **Separation of Concerns:** The batch scanner and Universal scanner are math-only to preserve tokens.
- **In-Memory Caching:** Analysis results are cached for 60 minutes per ticker.
- **Fail-Safe Mechanism:** Automatic IV simulation if MarketData API quota is exhausted (203/401 handling).

## Coding Standards
- **Backend:** Use `python-dotenv` for all secrets; include 'Quant Reasoning' docstrings.
- **Frontend:** TypeScript for type safety; Tailwind CSS for "Bloomberg-style" UI.
- **Intelligence:** All analysis must synthesize quant gates with institutional technicals.

## The Centaur Architecture: Bridging Data Gaps
To perform as the Senior Quant and overcome local API limitations (exhausted IV quotas, lack of VoV, and blindspots in liquidity depth), the system strictly utilizes a "Centaur" hybrid model:

**Phase 1: The Air-Gap (External "Gem" Lead)**
- **Role:** Macro Synthesizer & Volatility Purge.
- **Data Source:** IBKR Mobile / OPRA Live Feed.
- **Operations:** Processes **Sieve 1** (Massive Liquidity) and **Sieve 2** (Volatility Mismatch).
- **High-Fidelity Gates (Proposed):** 
    - **ADV (Stock):** > 5,000,000 shares.
    - **Option Volume:** > 10,000 contracts/day.
    - **Market Cap:** > $10 Billion.
- **Handoff:** Identifies the top finalists and passes them to the local operator for "Centaur Mode" entry.

**Phase 2: Local Compute (Options IQ Python Backend)**
- **Role:** Kinetic Timing & Gamma Execution.
- **Context:** Operates under the assumption that IV and Liquidity are *pre-verified* by the Gem.
- **Operations:** 
    - **Sieve 3:** Fractal Squeeze (Price Compression Velocity).
    - **Sieve 4:** Institutional RVOL (Volume Expansion/Relative Strength).
    - **Gate 1b:** Liquidity Gravity (Bid/Ask size asymmetry check).
- **Execution:** Once the trade is logged, the backend assumes total control, monitoring live Delta to trigger the **10% Gamma Surge Trailing Stop** when Delta crosses 0.70.
    - *Note:* Surge activation is a **one-way latch** by design. Once the trailing stop is engaged, it remains active even if Delta subsequently drifts below 0.70, ensuring structural profits are protected.

**The "Centaur Handoff" Logic:**
When a ticker is entered via "Centaur Mode," the local engine bypasses the "Discovery" anxiety of IV simulation and focuses exclusively on the mathematical precursor to volatility expansion (The Kinetic Squeeze).

