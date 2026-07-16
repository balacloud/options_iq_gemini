# Options IQ Gemini: Quant Truth Audit Framework

This document defines the automated and manual procedures for ensuring **Cohesiveness, Correctness, and Alignment to Truth** across the Options IQ ecosystem.

## 🏛️ The Three Pillars of Truth

### 1. Architectural Cohesion (Docs vs. Design)
*   **Checklist:**
    *   Do API endpoints match `gemini.md`? (Includes `/analyze?centaur=true` and `/analyze/centaur`).
    *   Does the "Fantastic 4-Sieve" align with `app.py`? (Includes Gate 1b Liquidity Gravity).
    *   **Fail-Safe Check:** Is Simulation Fallback active and documented?
    *   **Fail-Loud Scanner:** Does `/scan/universal` abort if MarketData API is simulated?

### 2. Syntactic Integrity (Design vs. Code)
*   **Checklist:**
    *   **Vectorization:** Are indicators in `quant_math.py` using `pandas`?
    *   **Sanitization:** Are API keys `.strip()`ed?
    *   **System Date:** Is `datetime.now()` injected into the Gemini prompt?
    *   **Greeks Logic:** Does `/journal/monitor` calculate Efficiency Parity correctly?
    *   **Null-Quote Resilience:** Does `/journal/monitor` survive `"greeks": null` / `"last": null` quotes with per-row isolation (one dead quote skips one row; null last is never marked 0.0)?
    *   **IVR Integrity:** Does `analyze_centaur` reject a missing/non-numeric `iv_rank_52w` with `MISSING_IVR` (never a pre-verified-looking sentinel)?
    *   **Gamma Surge:** Does the 10% Trailing Stop trigger relative to the High Water Mark?
    *   **State Preservation:** Does `PUT /journal/update` preserve `gamma_surge_active` and `high_water_mark`?
    *   **Hard Floor:** Is the 0.25 Delta Stop enforced in the UI logic?

### 3. Behavioral Truth (Code vs. Execution)
*   **Checklist:**
    *   **Kill-Zone Active:** Does the scanner return 0 results in toxic regimes if liquidity isn't found?
    *   **Liquidity Gravity:** Does the system reject setups with Ask Size > 3x Bid Size?
    *   **Inertia Warning:** Do trades > 5 days show the "Stagnation" flag?
    *   **OCC Mapping:** Do logged trades correctly associate with live Tradier symbols?
    *   **FWD_TEST Exclusion:** Are journal rows with `setup_context` starting `FWD_TEST:` excluded from every performance tally? (Standing rule, July–~Sep 2026 — see KNOWN_ISSUES.md.)

## 🤖 The "Auditor" Agent Protocol
To run this audit, invoke the Gemini CLI with the following prompt:
> *"Run the Quant Truth Audit. Cross-reference Docs/research.md and history.md against app.py. Verify the 'VIX Kill-Zone', 'Delta Monitor', 'Liquidity Gravity', and 'Gamma Surge' implementations. Identified any 'Truth Drift' in Phase 11."*

## 📅 Weekly Audit Schedule
*   **Frequency:** Every Friday / End of Phase.
*   **Current State (July 15, 2026 — Session 23):** **✅ AUDIT PASSED** (All prior findings verified).
    *   **RESOLVED:** The mathematical foundation of `quant_math.py` is fully verified via automated `test_quant_math.py` suite. Universal Scanner now perfectly translates Daily TV volatility to Annualized IV.
    *   **RESOLVED:** Gamma Velocity tracking is fully deployed. `last_gamma` is preserved through DB updates, and the Delta Monitor dynamically adjusts the trailing stop from 10% to 5% upon Gamma collapse.
*   **Previous State (July 6, 2026 — Session 22, Session 21 relay applied):** **⚠️ AUDIT PASSED WITH FINDINGS CARRIED**
    *   **RESOLVED — FABLE_5_REVIEW.md Items:**
        *   TTL timezone hole: Fixed in `POST /analyze/centaur` by enforcing timezone-awareness and rejecting negative elapsed time.
        *   50-contract noise filter: Implemented in `calculate_liquidity_gravity`.
        *   Weekly squeeze not implemented: Implemented as an optional `sieve_weekly_squeeze` flag in `scan_universal`.
*   **Previous State (July 4, 2026):** **⚠️ AUDIT PASSED WITH 3 FINDINGS** (36 checks total, 33 clean).
    *   **Finding #1 (MED):** `generate_deterministic_quant_report` has no secondary OI floor check (oi > 500). Could allow low-OI contracts through the fallback path.
    *   **Finding #2 (RESOLVED):** `get_earnings_date` safely traps missing Tradier fundamentals endpoint data (404), ensuring fail-safe warnings rather than silent progression.
    *   **Finding #3 (MED):** "Stagnation" inertia warning (>5 days open without hitting target/stop) is NOT implemented in `/journal/monitor`. Documented in AUDIT.md but never built.
    *   **Finding #4 (LOW):** `POST /analyze/centaur` only processes `list(finalists.keys())[0]`. Multi-finalist payloads silently drop all but the first key. Needs documentation or loop support.
    *   **Contract Hardening (Phase 13):** `jsonschema` enforcement implemented in `/analyze/centaur`. Missing fields or edge violations (IV/HV >= 1.0, IVR > 45) fail loud (400) automatically.
*   **Previous State (June 23, 2026):** **Audit PASSED**.
    *   **Phase 12 Ingestion Gate:** `POST /analyze/centaur`, paste UI, Tradier token validation, and unified Gate 1b are stable and verified.
    *   **Centaur Stage 1 Funnel Alignment:** Audit of `/Users/balajik/projects/trading-intelligence-hub/skill-ibkr-radar.md` and `skill-directional-builder.md` completed. Confirmed alignment of settings (`IV/HV` floor at 40%, IV bounds `0.03 to 0.50`, volume caps removed).
    *   **Documentation Sync:** Flowchart and calibration logs persistent in `PROTOCOL.md` and `Docs/IBKR_SCANNER_SETTINGS.md`.
