# OPTIONS IQ: GEMINI STATE HANDOFF
> **Auto-Generated on:** 2026-07-20 16:23:52
> **Purpose:** Single source of truth for the next Gemini session. Read this file immediately upon connecting to understand the exact state of the project.

---

## 1. 🏗️ Latest Architectural Changes (From history.md)
## Phase 17: Forward Test Lockdown & Hub Audit Resolution (July 20, 2026 - Session 29)
- **Goal:** Address the hub's Session 28 audit findings and lock down the methodology for forward testing.
- **Key Outcomes:**
    1. **FWD_TEST Resolution Lockdown:** Protected `PUT /journal/close/<id>` and `PUT /journal/update/<id>` from closing `FWD_TEST` tagged rows. The frontend's "STOP HIT" button can no longer bypass the hub's strict close-of-day mid-pricing evaluation. All automated closes are now forced through `PATCH /journal/resolve/<id>`.
    2. **Gamma Velocity Fix:** Repaired a DB state bug where manual updates wiped out `last_gamma`, restoring true Gamma Velocity tracking.
    3. **Fail-Loud Edge Enforcement:** Re-engineered the Centaur ingestion gate to strictly fail loud (400) if `volatility.iv_hv_ratio` is missing, and to rigidly enforce the `>= 100.0` Volatility Mismatch threshold.
    4. **Forward Test Insights (Early Data):** First real forward test results show wild asymmetry. REJECTs (e.g. OKLO, MP) generated +70-80% explosive wins right alongside SURVIVORs. Sharp losers are mechanically cut between -30% to -50%. The underlying kinetic timing signal (Fractal Squeeze + RVOL) is proving incredibly violent, suggesting the secondary IV/HV edge might be less predictive of the initial pop than anticipated, or the current market regime is lifting all compression setups.
- **Status:** Backend armor is fully locked down and ready for unattended forward test resolution by the hub.

---

## 2. 🛑 Current Roadblocks & Technical Debt (From KNOWN_ISSUES.md)
## 🛑 Active Issues
1.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
2.  **Tradier API Sub-Feed Quirk:** The local Tradier token is active and retrieving options chains. However, the `fundamentals/calendars` endpoint returns 404. The `get_earnings_date` safely traps this by returning `EARNINGS_UNKNOWN`, but since the fallback explicitly does *not* veto on "unknown", the earnings-date gate can never actually veto a real date. This acts as a warn-only behavior rather than a hard veto.
3.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

---

## 3. 🛡️ Verification & Audit State (From AUDIT.md)
*   **Current State (July 20, 2026 — Session 29):** **✅ AUDIT PASSED**
    *   **RESOLVED:** All Hub Session 28 findings fixed (`last_gamma` preservation, `analyze_centaur` 500 error, strict `iv_hv_ratio` fail-loud, relative path schema loads).
    *   **RESOLVED:** FWD_TEST positions locked to `PATCH /journal/resolve` to prevent methodology bypasses.
*   **Previous State (July 15, 2026 — Session 23):** **✅ AUDIT PASSED** (All prior findings verified).
    *   **RESOLVED — FABLE_5_REVIEW.md Items:**
        *   TTL timezone hole: Fixed in `POST /analyze/centaur` by enforcing timezone-awareness and rejecting negative elapsed time.
        *   50-contract noise filter: Implemented in `calculate_liquidity_gravity`.
        *   Weekly squeeze not implemented: Implemented as an optional `sieve_weekly_squeeze` flag in `scan_universal`.
*   **Previous State (July 4, 2026):** **⚠️ AUDIT PASSED WITH 3 FINDINGS** (36 checks total, 33 clean).
    *   **Finding #1 (MED):** `generate_deterministic_quant_report` has no secondary OI floor check (oi > 500). Could allow low-OI contracts through the fallback path.
    *   **Finding #2 (RESOLVED):** `get_earnings_date` safely traps missing Tradier fundamentals endpoint data (404), ensuring fail-safe warnings rather than silent progression.
    *   **Finding #3 (MED):** "Stagnation" inertia warning (>5 days open without hitting target/stop) is NOT implemented in `/journal/monitor`. Documented in AUDIT.md but never built.
    *   **Finding #4 (LOW):** `POST /analyze/centaur` only processes `list(finalists.keys())[0]`. Multi-finalist payloads silently drop all but the first key. Needs documentation or loop support.
    *   **Contract Hardening (Phase 13):** `jsonschema` enforcement implemented in `/analyze/centaur`. Missing fields or edge violations (iv_hv_ratio >= 100.0, IVR > 45) fail loud (400) automatically.
*   **Previous State (June 23, 2026):** **Audit PASSED**.
    *   **Phase 12 Ingestion Gate:** `POST /analyze/centaur`, paste UI, Tradier token validation, and unified Gate 1b are stable and verified.
    *   **Centaur Stage 1 Funnel Alignment:** Audit of `/Users/balajik/projects/trading-intelligence-hub/skill-ibkr-radar.md` and `skill-directional-builder.md` completed. Confirmed alignment of settings (`IV/HV` floor at 40%, IV bounds `0.03 to 0.50`, volume caps removed).
    *   **Documentation Sync:** Flowchart and calibration logs persistent in `PROTOCOL.md` and `Docs/IBKR_SCANNER_SETTINGS.md`.

---

## 4. 🛰️ The Centaur Bridge (Stage 1 to Stage 2)
- **Schema:** `Docs/CENTAUR_SCHEMA_v2.json`
- **Ingestion:** `POST /analyze/centaur` (Strict jsonschema validation active, TTL: 30-min).
- **Hard Gates:** iv_hv_ratio >= 100.0 (Edge Violation), IVR > 45 (Volatility Tax).
