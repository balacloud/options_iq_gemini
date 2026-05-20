# Options IQ Gemini: Quant Truth Audit Framework

This document defines the automated and manual procedures for ensuring **Cohesiveness, Correctness, and Alignment to Truth** across the Options IQ ecosystem.

## 🏛️ The Three Pillars of Truth

### 1. Architectural Cohesion (Docs vs. Design)
*   **Checklist:**
    *   Do API endpoints match `gemini.md`? (Includes `/analyze?centaur=true`).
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
*   **Current State:** Audit PASSED. (Post-Session 5 External Review Remediation).
