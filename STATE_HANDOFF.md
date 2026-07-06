# OPTIONS IQ: GEMINI STATE HANDOFF
> **Auto-Generated on:** 2026-07-06 13:12:15
> **Purpose:** Single source of truth for the next Gemini session. Read this file immediately upon connecting to understand the exact state of the project.

---

## 1. 🏗️ Latest Architectural Changes (From history.md)
## Phase 14: Forward-Test Onboarding (Session 21 Relay Application — July 6, 2026)
- **Goal:** Apply the hub's Session 21 relay so the survivors-vs-rejects forward test can start writing tagged rows into the paper-trade journal without corrupting local records or crashing the monitor.
- **Key Decisions:**
    1. **MISSING_IVR Fail-Loud Gate:** Removed the `"IBKR_VERIFIED"` sentinel default in `analyze_centaur`. A missing or non-numeric `volatility.iv_rank_52w` now returns 400 `MISSING_IVR` instead of a string that reads as pre-verified data (Golden Rule: return null, not a plausible fake). The guard stands independently of the jsonschema gate, which is silently skipped when `CENTAUR_SCHEMA` fails to load — the sentinel path was live code, not dead code.
    2. **Delta Monitor Fault Isolation:** `/journal/monitor` now wraps each trade in its own try/except and guards Tradier's `"greeks": null` (key present — the old `.get("greeks", {})` default never fired). One dead quote skips one row instead of 500ing marks for all real positions. Beyond the hub's ask: quotes with `"last": null` are skipped rather than coerced to 0.0, which would have false-triggered the STOP LOSS HIT alarm on healthy positions.
    3. **FWD_TEST Exclusion Rule (Rule 1, mandatory):** Journal rows whose `setup_context` starts with `FWD_TEST:SURVIVOR|` or `FWD_TEST:REJECT|` are the hub's forward-test entries (July–~September 2026) and are excluded from ALL performance tallies. Recorded in `.agents/AGENTS.md` (Cross-Repo Mandate #5) and `KNOWN_ISSUES.md` (Standing Operational Rules).
    4. **Hub State at Session Open:** `../trading-intelligence-hub/GEMINI_STATE_HANDOFF.md` added to the AGENTS.md session-open reading list (read-only input, regenerated at hub session close).
    5. **Regression Proof Without a Token:** `test_session21_relay.py` (fully mocked) proves the MISSING_IVR guard on schema-on and schema-off paths, the intact IVR>45 EDGE_VIOLATION gate, and the monitor's null-quote resilience. Runnable despite the dead Tradier token.
    6. **Confirmation Relay Drafted:** `HANDOFF_hub_confirmation_session22.md` (paste-ready) confirms all relay items back to the hub; forward test is clear to start logging from this side once the hub verifies.
- **Still Blocked:** Tradier token refresh (live chains + TBLA calendar verification), then the market-hours green-path Centaur run and forward-test dry run.

---

## 2. 🛑 Current Roadblocks & Technical Debt (From KNOWN_ISSUES.md)
## 🛑 Active Issues
1.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
2.  **Tradier API Token Expired:** The local Tradier token is dead, meaning live options chains cannot be pulled and the `test_tradier_calendar.py` verification for the TBLA Earnings fix is blocked.
3.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

---

## 3. 🛡️ Verification & Audit State (From AUDIT.md)
*   **Current State (July 6, 2026 — Session 22, Session 21 relay applied):** **⚠️ AUDIT PASSED WITH FINDINGS CARRIED** (relay items resolved; prior findings #1, #2, #4 remain open).
    *   **RESOLVED — `IBKR_VERIFIED` sentinel (hub cross-repo finding):** `analyze_centaur` no longer defaults a missing `iv_rank_52w` to a pre-verified-looking string. Missing/non-numeric → 400 `MISSING_IVR`; guard verified on both schema-on and schema-off paths by `test_session21_relay.py`.
    *   **RESOLVED — Monitor crash risk (Session 21 relay Rule 2):** `/journal/monitor` per-row try/except + null-greeks guard + null-last skip (a 0.0 mark would false-trigger the stop alarm). Verified by mocked test — one dead quote no longer 500s the book.
    *   **RESOLVED — Finding #3 (Stagnation warning):** implemented in `/journal/monitor` July 1 (`days_open >= 5` → `stagnation_warning`); exercised by the mocked monitor test (rows return the flag without error). Was incorrectly still listed as open on July 4.
    *   **NEW STANDING RULE — FWD_TEST exclusion:** rows with `setup_context` starting `FWD_TEST:` (hub forward test, July–~Sep 2026) are excluded from all performance tallies. Recorded in `.agents/AGENTS.md` Mandate #5 + `KNOWN_ISSUES.md`.
    *   **Finding #1 (MED, open):** `generate_deterministic_quant_report` has no secondary OI floor check (oi > 500).
    *   **Finding #2 (UNVERIFIED, open):** TBLA `get_earnings_date` substring fix — still blocked on the Tradier token; run `test_tradier_calendar.py` after refresh.
    *   **Finding #4 (LOW, open):** `POST /analyze/centaur` processes only the first finalist (now surfaced via `multi_finalist_warning`, still no loop support).
    *   **CARRIED FROM FABLE_5_REVIEW.md (open, not yet audited in):** fail-loud scanner regression (SIMULATION_MODE abort deleted), TTL timezone hole, 50-contract noise filter not implemented, weekly squeeze not implemented.
*   **Previous State (July 4, 2026):** **⚠️ AUDIT PASSED WITH 3 FINDINGS** (36 checks total, 33 clean).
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
