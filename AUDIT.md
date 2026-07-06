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
    *   **Gamma Surge:** Does the 10% Trailing Stop trigger relative to the High Water Mark?
    *   **State Preservation:** Does `PUT /journal/update` preserve `gamma_surge_active` and `high_water_mark`?
    *   **Hard Floor:** Is the 0.25 Delta Stop enforced in the UI logic?

### 3. Behavioral Truth (Code vs. Execution)
*   **Checklist:**
    *   **Kill-Zone Active:** Does the scanner return 0 results in toxic regimes if liquidity isn't found?
    *   **Liquidity Gravity:** Does the system reject setups with Ask Size > 3x Bid Size?
    *   **Inertia Warning:** Do trades > 5 days show the "Stagnation" flag?
    *   **OCC Mapping:** Do logged trades correctly associate with live Tradier symbols?

## 🤖 The "Auditor" Agent Protocol
To run this audit, invoke the Gemini CLI with the following prompt:
> *"Run the Quant Truth Audit. Cross-reference Docs/research.md and history.md against app.py. Verify the 'VIX Kill-Zone', 'Delta Monitor', 'Liquidity Gravity', and 'Gamma Surge' implementations. Identified any 'Truth Drift' in Phase 11."*

## 📅 Weekly Audit Schedule
*   **Frequency:** Every Friday / End of Phase.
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
