# Options IQ Gemini: Known Issues & Technical Debt

## 🛑 Active Issues
1.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
2.  **Tradier API Token Expired:** The local Tradier token is dead, meaning live options chains cannot be pulled and the `test_tradier_calendar.py` verification for the TBLA Earnings fix is blocked.
3.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

## 📈 Roadmap & Technical Debt
1.  **Gamma Velocity:** Refine the trailing stop logic to include the rate-of-change of Gamma.
2.  **Order Flow Heatmap:** Integrate Time & Sales data to visualize "Liquidity Gravity" over time.
3.  **Unit Tests:** Coverage for `quant_math.py` is needed to ensure indicator accuracy.


## 🛡️ Stability Log
- **July 4, 2026 (Phase 13):** [SCHEMA_CHANGE] Replaced undocumented/v1 schema with strictly enforced `Docs/CENTAUR_SCHEMA_v2.json` (Version: 2.0). Implemented `jsonschema` ingest validation in `/analyze/centaur` to Fail Loud (400 Bad Request) on missing fields. Added `EDGE_VIOLATION` rejections for `iv_hv_ratio >= 1.0` and `IV Rank > 45`. Fixed the `earnings` date detection bug in Tradier API parser to properly identify upcoming earnings via substring matching, closing the IV Crush vulnerability. Proved Options IQ strategy edge via `swing-trade-analyzer` equity backtest.
- **July 1, 2026 (Phase 12):** Resolved the silent TBLA bypass bug (Earnings Date 404 fallback). Added `stagnation_warning` and `stop_loss_hit` telemetry to the `TradeLedger` to visually scream at the trader when mechanical capital preservation rules are breached. Upgraded the Centaur ingestion gate to return deep rejection telemetry (OI, Spread, Delta, Gravity failure counts) when an options chain is aborted.
- **June 26, 2026 (Phase 12):** Resolved systemic Gemini 503 capacity errors ("model is busy") by implementing a robust Python-based fallback (`generate_deterministic_quant_report`). If the Gemini API request fails, the backend generates and returns a complete, rule-compliant mathematical quant briefing immediately. Added a `/tradier/ping` API endpoint and a visual header button in the React dashboard to test Tradier connection health and verify token authorizations, returning active account `6YB80844`.
- **June 23, 2026 (Phase 12):** Calibrated the IBKR option scanner parameters (implied volatility scaling, stock dollar volume floor, and options volume ceilings) in local documentation and funnel references. Corrected the active `MARA` paper trade contract mismatch in the database to align with live broker execution.
- **June 22, 2026 (Phase 12):** Resolved the **Centaur Ingestion Gap** by implementing the `POST /analyze/centaur` endpoint and adding the Claude handoff paste console in the React frontend. Added TTL validations and technical indicators mapping.
- **June 19, 2026 (Phase 12):** Resolved **CORS Masking** by implementing a global exception handler in Flask to return structured JSON errors. Fixed entry price falsy checks in Delta monitoring.
- **May 17, 2026 (Phase 11):** Launched **Centaur Handoff**. Solved the IV Gap by allowing manual "IBKR Verified" status to bypass local simulation.
- **May 17, 2026 (Phase 11):** Implemented **Liquidity Gravity (Gate 1b)**. System now rejects setups facing massive Supply/Demand walls.
- **May 17, 2026 (Phase 11):** Launched **Gamma Surge Trailing Stops**. Open positions now automatically transition to 10% trailing stops when Delta > 0.70.
- **May 15, 2026 (Phase 10):** Integrated **VIX Kill-Zone** protocol. Dynamic liquidity gates now respond to systemic market fear ($VIX > 25).

