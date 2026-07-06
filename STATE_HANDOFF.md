# OPTIONS IQ: GEMINI STATE HANDOFF
> **Auto-Generated on:** 2026-07-05 08:08:30
> **Purpose:** Single source of truth for the next Gemini session. Read this file immediately upon connecting to understand the exact state of the project.

---

## 1. 🏗️ Latest Architectural Changes (From history.md)
## Phase 13: Contract Hardening & Kinetic Timing Validation
- **Goal:** Eradicate multi-repo silent drops and begin validating the underlying kinetic timing signals.
- **Key Decisions:**
    1. **Strict Payload Validation (Fail Loud):** Created a unified `CENTAUR_SCHEMA_v2.json` and wired `jsonschema` into the Flask `POST /analyze/centaur` route. The engine now instantly rejects (400 Bad Request) any malformed or incomplete payload from the Stage 1 Hub, eliminating silent data drops.
    2. **Core Edge Enforcement:** Hard-gated the engine to automatically abort options processing if `iv_hv_ratio >= 1.0` or if `IV Rank > 45`, converting the math into strict architectural laws.
    3. **Directional Synchronization:** `get_quant_options` now strictly filters the Tradier options chain by the `trade_direction` inferred by the Hub (e.g., removing all Calls on a Bearish setup). 
    4. **The TBLA Earnings Fix (Unverified):** Hardened the `get_earnings_date` function to identify earnings strings via substring match. (Pending verification via `test_tradier_calendar.py` upon token renewal).
    5. **Proxy Equity Backtest (Kinetic Timing Only):** Built `options_edge_backtest.py` leveraging the `swing-trade-analyzer` equity backtesting engine. Tested the "Kinetic Timing" setup (Squeeze + RVOL + Trend) across 3 years on 5 top tech stocks. Result: 63.6% Win Rate, +6.5% MFE, and -4.4% MAE over an average 6.5-day hold. 
        - **Refined Findings:** The positive edge concentrates almost entirely in the *compression gate* (realized-vol-compression proxy, separate from the TTM Squeeze base signal). The trend filter alone is statistically indistinguishable from random. There is severe Bear-Regime risk (no stand-down gate exists yet to stop firing during macro drawdowns), and the Put side has strictly zero coverage. Historical validation of the actual IV/HV options pricing edge remains pending.
    6. **Automated Operational Discipline:** Adopted the "5 Golden Rules of Quant Truth" directly into the agent persona (`AGENTS.md`). Automated the Session Open/Close protocols via native Antigravity Custom Skills, ensuring deterministic, token-free generation of the `STATE_HANDOFF.md` via `python3 scripts/generate_handoff.py` on every session exit.

---

## 2. 🛑 Current Roadblocks & Technical Debt (From KNOWN_ISSUES.md)
## 🛑 Active Issues
1.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
2.  **Tradier API Token Expired:** The local Tradier token is dead, meaning live options chains cannot be pulled and the `test_tradier_calendar.py` verification for the TBLA Earnings fix is blocked.
3.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

---

## 3. 🛡️ Verification & Audit State (From AUDIT.md)
*   **Current State (July 4, 2026):** **⚠️ AUDIT PASSED WITH 3 FINDINGS** (36 checks total, 33 clean).
    *   **Finding #1 (MED):** `generate_deterministic_quant_report` has no secondary OI floor check (oi > 500). Could allow low-OI contracts through the fallback path.
    *   **Finding #2 (UNVERIFIED):** `get_earnings_date` logic fixed via substring matching `("earnings" in str(event).lower())` during Phase 13. However, because the Tradier token is expired, this fix has not been verified against a live payload. Pending action: Run `test_tradier_calendar.py` once the token is refreshed to confirm the dictionary parsing matches Tradier's schema.
    *   **Finding #3 (MED):** "Stagnation" inertia warning (>5 days open without hitting target/stop) is NOT implemented in `/journal/monitor`. Documented in AUDIT.md but never built.
    *   **Finding #4 (LOW):** `POST /analyze/centaur` only processes `list(finalists.keys())[0]`. Multi-finalist payloads silently drop all but the first key. Needs documentation or loop support.
    *   **Contract Hardening (Phase 13):** `jsonschema` enforcement implemented in `/analyze/centaur`. Missing fields or edge violations (IV/HV >= 1.0, IVR > 45) fail loud (400) automatically.
*   **Previous State (June 23, 2026):** **Audit PASSED**.
    *   **Phase 12 Ingestion Gate:** `POST /analyze/centaur`, paste UI, Tradier token validation, and unified Gate 1b are stable and verified.
    *   **Centaur Stage 1 Funnel Alignment:** Audit of `/Users/balajik/projects/trading-intelligence-hub/skill-ibkr-radar.md` and `skill-directional-builder.md` completed. Confirmed alignment of settings (`IV/HV` floor at 40%, IV bounds `0.03 to 0.50`, volume caps removed).
    *   **Documentation Sync:** Flowchart and calibration logs persistent in `PROTOCOL.md` and `Docs/IBKR_SCANNER_SETTINGS.md`.

---

## 4. 🛰️ The Centaur Bridge (Stage 1 to Stage 2)
- **Schema:** `Docs/CENTAUR_SCHEMA_v2.json`
- **Ingestion:** `POST /analyze/centaur` (Strict jsonschema validation active, TTL: 30-min).
- **Hard Gates:** iv_hv_ratio >= 1.0 (Edge Violation), IVR > 45 (Volatility Tax).
