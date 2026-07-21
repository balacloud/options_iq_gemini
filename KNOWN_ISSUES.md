# Options IQ Gemini: Known Issues & Technical Debt

## 📌 Standing Operational Rules
1.  **FWD_TEST Row Exclusion (Rule 1 — MANDATORY, active July–~September 2026, possibly through Oct 31):** The hub's survivors-vs-rejects forward test writes journal rows via `POST /journal/log` with `setup_context` starting `FWD_TEST:SURVIVOR|` or `FWD_TEST:REJECT|`. **Exclude these rows from all performance tallies** (the `history.md` W/L record and any computed win-rate stats). REJECT rows are hypothetical control positions that deliberately failed a hub gate. Monitor alarms/500s involving a `FWD_TEST:` row need no action. Design: `../trading-intelligence-hub/research/forward_test/FORWARD_TEST_PROTOCOL.md`. Also recorded in `.agents/AGENTS.md` (Cross-Repo Mandate #5).

## 🛑 Active Issues
1.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
2.  **Tradier API Sub-Feed Quirk:** The local Tradier token is active and retrieving options chains. However, the `fundamentals/calendars` endpoint returns 404. The `get_earnings_date` safely traps this by returning `EARNINGS_UNKNOWN`, but since the fallback explicitly does *not* veto on "unknown", the earnings-date gate can never actually veto a real date. This acts as a warn-only behavior rather than a hard veto.
3.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

## 🗺️ Roadmap (Next Priorities)
1.  **Order Flow Heatmap:** Integrate Time & Sales data to visualize "Liquidity Gravity" over time.
2.  **Cross-Asset Volatility:** Integrate VIX term structure analysis for macro-hedging.


## 🛡️ Stability Log
- **July 15, 2026 (Phase 16):** Fully integrated `last_gamma` persistence to the ledger for Gamma Velocity tracking (trailing stops aggressively tighten to 5% if gamma drops by 20% while in surge). The Universal Scanner was fixed to accurately convert daily to annualized volatility. Complete unit tests written for all `quant_math.py` gating indicators.
- **July 11, 2026 (Phase 15):** Tradier unblocked. `get_earnings_date` safe-fail logic proven. FWD test telemetry added.
- **July 6, 2026:** Rule 1 FWD_TEST exclusion active (Session 21 relay). Monitor row isolation active (one bad quote no longer 500s the monitor). IVR pre-verified sentinel removed (strict jsonschema typing). Stagnation warning active. broker execution.
- **July 4, 2026 (Phase 13):** [SCHEMA_CHANGE] Replaced undocumented/v1 schema with strictly enforced `Docs/CENTAUR_SCHEMA_v2.json` (Version: 2.0). Implemented `jsonschema` ingest validation in `/analyze/centaur` to Fail Loud (400 Bad Request) on missing fields. Added `EDGE_VIOLATION` rejections for `iv_hv_ratio >= 1.0` and `IV Rank > 45`. Fixed the `earnings` date detection bug in Tradier API parser to properly identify upcoming earnings via substring matching, closing the IV Crush vulnerability. Proved Options IQ strategy edge via `swing-trade-analyzer` equity backtest.
- **July 1, 2026 (Phase 12):** Resolved the silent TBLA bypass bug (Earnings Date 404 fallback). Added `stagnation_warning` and `stop_loss_hit` telemetry to the `TradeLedger` to visually scream at the trader when mechanical capital preservation rules are breached. Upgraded the Centaur ingestion gate to return deep rejection telemetry (OI, Spread, Delta, Gravity failure counts) when an options chain is aborted.
- **June 26, 2026 (Phase 12):** Resolved systemic Gemini 503 capacity errors ("model is busy") by implementing a robust Python-based fallback (`generate_deterministic_quant_report`). If the Gemini API request fails, the backend generates and returns a complete, rule-compliant mathematical quant briefing immediately. Added a `/tradier/ping` API endpoint and a visual header button in the React dashboard to test Tradier connection health and verify token authorizations, returning active account `6YB80844`.
- **June 23, 2026 (Phase 12):** Calibrated the IBKR option scanner parameters (implied volatility scaling, stock dollar volume floor, and options volume ceilings) in local documentation and funnel references. Corrected the active `MARA` paper trade contract mismatch in the database to align with live broker execution.
- **June 22, 2026 (Phase 12):** Resolved the **Centaur Ingestion Gap** by implementing the `POST /analyze/centaur` endpoint and adding the Claude handoff paste console in the React frontend. Added TTL validations and technical indicators mapping.
- **June 19, 2026 (Phase 12):** Resolved **CORS Masking** by implementing a global exception handler in Flask to return structured JSON errors. Fixed entry price falsy checks in Delta monitoring.
- **May 17, 2026 (Phase 11):** Launched **Centaur Handoff**. Solved the IV Gap by allowing manual "IBKR Verified" status to bypass local simulation.
- **May 17, 2026 (Phase 11):** Implemented **Liquidity Gravity (Gate 1b)**. System now rejects setups facing massive Supply/Demand walls.
- **May 17, 2026 (Phase 11):** Launched **Gamma Surge Trailing Stops**. Open positions now automatically transition to 10% trailing stops when Delta > 0.70.

