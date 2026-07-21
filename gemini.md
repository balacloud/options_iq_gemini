# Project: Options IQ Gemini
**Goal:** A high-precision, first-principles options discovery engine.

## Core Architecture
- **Backend:** Python / Flask (Port 5002)
- **Frontend:** React + Vite + Tailwind CSS (Port 5175)
- **Data Source:** Tradier API (Live/Paper)
- **Intelligence:** Gemini 1.5 Flash (via modern `google-genai` SDK).
- **Execution Model:** "Junior Analyst → Senior Partner" (Math-driven Leads → LLM-driven Synthesis).
- **Verification:** "Quant Truth" Audit Framework (SOP for alignment verification).
- **Resilience:** Fail-Safe Simulation Fallback for volatile API dependencies.

## Trading Philosophy (First Principles)
- **Focus:** Single-legged directional plays (Calls/Puts).
- **Time Horizon:** 21 to 35 Days to Expiration (DTE).
- **The "Gate" Logic:** 
    1. **Liquidity First:** Bid/Ask spread < 10% (Tighter 2% if VIX > 25). Open Interest > 500.
    2. **Liquidity Gravity (Gate 1b):** Mandatory check for order book asymmetry (Ask Size < 3x Bid Size for Calls). Unified across all discovery endpoints.
    3. **Probability Second:** Target Delta between 0.45 and 0.60. (0.25 Hard Exit Floor).
    4. **Efficiency Third:** Rank by Delta/Theta ratio (Maximize move vs. Minimize decay).
- **The "Fantastic 4-Sieve" (Universal Scanner):**
    1. **Liquidity Lock:** Daily Volume >= 5,000,000 shares AND Option Volume >= 10,000.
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
- `POST /analyze/centaur`: **Centaur Ingestion Gate**. Accepts the normalized handoff JSON payload from Claude MCP, validates TTL, and maps parameters directly to options chain discovery.
- `GET /discover`: **Options Discovery**. Returns high-precision options candidates based on institutional Gate logic for specific tickers.
- `POST /journal/log`: **Trade Logging**. Logs a new paper trade (the write path that FWD_TEST exclusion rules depend on).
- `GET /journal/history`: Returns full history of logged paper trades.
- `GET /journal/monitor`: **Institutional Delta Monitor**. Tracks live Greeks, Efficiency Parity, and enforces **Gamma Surge Trailing Stops**. Per-row fault isolation (Phase 14): a quote with `"greeks": null` or `"last": null` skips that row instead of failing the endpoint — a null last price is never coerced to 0.0 (which would false-trigger the stop-loss alarm).
- **Forward-Test Rows (active July–~Sep 2026):** journal rows whose `setup_context` starts with `FWD_TEST:` belong to the hub's survivors-vs-rejects forward test and are **excluded from all performance tallies** (see `KNOWN_ISSUES.md` → Standing Operational Rules and `.agents/AGENTS.md` Mandate #5).
- `PUT /journal/update/<id>`: Updates an existing journal entry.
- `DELETE /journal/delete/<id>`: Removes a journal entry.
- `PUT /journal/close/<id>`: Closes an open position and records final P/L.
- `PATCH /journal/resolve/<id>`: **Hub Automation Resolution**. Safely resolves a trade without overwriting other fields (built for the hub's forward-test tooling).
- `GET /tradier/ping`: **Tradier Connection Health Verification** endpoint. Validates token authorization and connectivity, returning account profile data.

## Quota Management (Gemini Free Tier)
To ensure the system stays within the Gemini 1.5 Flash free quota and maintains high availability:
- **Separation of Concerns:** The batch scanner and Universal scanner are math-only to preserve tokens.
- **In-Memory Caching:** Analysis results are cached for 60 minutes per ticker.
- **Fail-Safe Mechanism:** Automatic IV simulation if MarketData API quota is exhausted (203/401 handling).
- **Deterministic Fallback:** If the Gemini API key is rate-limited (429) or experiences temporary outages/capacity overloads (503), the engine automatically falls back to generating a deterministic quant report in Python (`generate_deterministic_quant_report`) containing the mathematical trade parameters.

## Coding Standards
- **Backend:** Use `python-dotenv` for all secrets; include 'Quant Reasoning' docstrings.
- **Frontend:** TypeScript for type safety; Tailwind CSS for "Bloomberg-style" UI.
- **Intelligence:** All analysis must synthesize quant gates with institutional technicals.

## The Centaur Architecture: Bridging Data Gaps
To perform as the Senior Quant and overcome local API limitations (exhausted IV quotas, lack of VoV, and blindspots in liquidity depth), the system strictly utilizes a "Centaur" hybrid model divided into an external air-gapped MCP scanner and local validation:

**Stage 1 & 1.5: The Air-Gap (External "Gem" Lead - Claude MCP)**
1. **IBKR Snapshot (Claude Skill):** 
   - **Data Source:** IBKR Scanner. Filters the 3,700+ stock universe down to 3-4 finalists.
   - **Operations:** Analyzes Volatility Regime, IVR (Implied Volatility Rank < 45), Flow, and Range Position.
2. **IBKR History (Claude Skill):**
   - **Data Source:** IBKR Client Portal API (via MCP).
   - **Operations:** Collects raw historical data arrays, analyzes Trend direction (Price > SMA 200), Momentum, Squeeze compression, Support/Resistance levels, and Relative Volume (RVOL).
   - **Handoff:** Generates and outputs a normalized JSON payload conforming to `CENTAUR_SCHEMA_v2.json`.

**Stage 2 & 3: Local Compute (Options IQ Python Backend & UI)**
- **Ingestion:** Flask backend ([app.py](file:///Users/balajik/projects/options_iq_gemini/app.py)) accepts the JSON payload via `POST /analyze/centaur`, actively validates it using `jsonschema` against `CENTAUR_SCHEMA_v2.json` to fail loud (400) on malformed shapes, verifies timestamp TTL (30-min expiration), and maps pre-calculated indicators directly. A missing or non-numeric `volatility.iv_rank_52w` fails loud with `MISSING_IVR` (400) independently of the schema gate — it is never defaulted to a sentinel that reads as pre-verified data (Phase 14).
- **Operations:** 
  - **Sieve 3:** Executes Fractal Squeeze calculations (via [quant_math.py](file:///Users/balajik/projects/options_iq_gemini/quant_math.py)).
  - **Gate 1b:** Evaluates order book depth using [calculate_liquidity_gravity](file:///Users/balajik/projects/options_iq_gemini/quant_math.py#L112) (aborts bullish setups if Ask size >= 3x Bid size, with a 50-contract noise filter).
  - **Greeks & Strikes:** Filters local options chain for 0.45 - 0.60 Delta and checks the 30-day earnings gate.
- **Execution & Monitoring:** Commits verified trades to `trades.db`. The Delta Monitor tracks open positions, visually enforcing the 30% Hard Stop (`STOP LOSS HIT` alarm), the 5-day Inertia Trap (`STAGNANT` warning), the 0.25 Delta Hard-Stop, and the one-way 10% trailing stop once **Gamma Surge** is triggered (Delta >= 0.70). Furthermore, it tracks **Gamma Velocity**; if Gamma decays rapidly (<-20% between polls) while in Surge, the trailing stop dynamically tightens from 10% to 5% to lock in peak premium.
- **Telemetry:** In the event an options chain fails the institutional gates, the Centaur Ingestion Gate explicitly returns the rejection telemetry (failed OI, Delta, Spread, Gravity counts) to the UI to educate the trader.
