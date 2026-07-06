# Options IQ Gemini: Operational Protocols

This document defines the standard operating procedures for initiating and concluding a session with the Gemini CLI.

## 🏁 Session Start Protocol
When starting a new session, follow these steps to ensure the engine context is fully loaded:

1.  **Load Context:** Invoke `gemini.md` first.
2.  **Verify State:** Verify if the backend (Port 5002) and frontend (Port 5175) are responsive.
3.  **Restore Memory:** Review `history.md` for the latest Phase updates.
4.  **Sync Progress:** Check `KNOWN_ISSUES.md` and `README.md` for any pending architectural flags.
5.  **MCP Pipeline:** If the session involves processing a Claude MCP handoff payload or working on the `/analyze/centaur` endpoint, load `Docs/CLAUDE_MCP_SKILL_HANDOFF.md`. This document defines the Stage 1 skill schema, the exact field-to-endpoint mapping, confirmed MCP gaps, and the Stage 2 execution checklist.

## 🛑 Session Close Protocol
Before ending a session, ensure the system state is preserved. Every "Close" command must update the following stack:

1.  **`history.md`**: Summarize all code, architectural changes, and trade results (Phase-based).
2.  **`gemini.md`**: Update core architecture and API endpoints to the "latest stable."
3.  **`handoff_summary.md`**: Generate a fresh synchronization report for external LLM guidance.
4.  **`KNOWN_ISSUES.md`**: Record new technical debt, API status, or bugs discovered.
5.  **`README.md`**: Update features or setup instructions if new modules were added.
6.  **`AUDIT.md`**: Ensure the "Pillars of Truth" reflect new logic (e.g., Sieve changes).
7.  **`database.py` / Trade Logs**: Verify all manual IBKR syncs are persistent.
8.  **`Docs/CLAUDE_MCP_SKILL_HANDOFF.md`**: If `app.py /analyze/centaur`, `quant_math.py`, or the Claude skill schema changed this session — update the payload structure, the field-to-endpoint mapping table, and the version log. This document is Gemini's contract with Stage 1; stale entries cause silent schema drift.
9.  **Contract Version Check**: If `Docs/CENTAUR_SCHEMA_v2.json`'s `x-contract-version` changed this session (new/removed/retyped field), log it in `KNOWN_ISSUES.md` under a `SCHEMA_CHANGE` tag with the old and new version. The hub's own session-open should diff its copy of the schema against this file and flag a mismatch before generating another handoff payload.
10. **Auto-Generate State Handoff**: Execute `python3 scripts/generate_handoff.py` to compile the latest `history.md`, `KNOWN_ISSUES.md`, and `AUDIT.md` into a single `STATE_HANDOFF.md` file. This file serves as the unified starting point for the next session.

## 🛰️ The Centaur Stage 1-2 Funnel Protocol

All directional options discovery must strictly proceed through the multi-stage "Centaur" funnel to conserve local API quotas and guarantee data integrity:

```mermaid
flowchart TD
    A["Stage 0: IBKR Platform Scanner (3,700+ Stocks)"] -->|"Filtered by Settings Grid"| B["Stage 1: [skill-ibkr-radar] (5-10 'Survivors')"]
    B -->|"Sieve 1 (IVR <= 45), Sieve 2 (IV/HV 40%-100%), Sieve 4 (Volume)"| C["Stage 1.5: [skill-directional-builder] (Top 3 Finalists)"]
    C -->|"10-Step MCP Enrichment & Squeeze Verification"| D["Stage 2: Options IQ Ingestion Gate (CENTAUR_SCHEMA_v2)"]
    D -->|"POST /analyze/centaur (TTL Check, VIX regime spread check)"| E["Stage 2.5: Tradier Chain Match & Gate 1b (Liquidity Gravity)"]
    E -->|"Gemini synthesis & Trade Plan construction"| F["Stage 3: SQLite Latch & Execution (trades.db)"]
    F -->|"Delta Monitor & Gamma Surge Trailing Stops"| G["Live Position Management"]
```

### Funnel Component Audits:
1.  **IBKR Scanner Settings:** Verified under [Docs/IBKR_SCANNER_SETTINGS.md](file:///Users/balajik/projects/options_iq_gemini/Docs/IBKR_SCANNER_SETTINGS.md). Ensure IV / Historical Vol % is set to `40% - 100%` and Options Implied Volatility is `0.03 - 0.50` (decimal).
2.  **`skill-ibkr-radar`:** Located in external repository `/Users/balajik/projects/trading-intelligence-hub/skill-ibkr-radar.md`. Ranks survivors by IV/HV edge, ensuring a safety floor of 40% to guard against data artifacts.
3.  **`skill-directional-builder`:** Located in `/Users/balajik/projects/trading-intelligence-hub/skill-directional-builder.md`. Enriches the top candidates with technical indicator context (TTM Squeeze, EMA Stack, RSI).
4.  **Local Ingestion:** Handled by `POST /analyze/centaur` in `app.py`. Validates the 30-minute timestamp TTL, pulls options chain, and executes **Gate 1b (Liquidity Gravity)** and Delta/DTE/Spread screening.

## 🛡️ Anti-Hallucination & Golden Rules
To prevent schema drift, fake documentation, and multi-repo gaps, the following Golden Rules are active:

1.  **"Code First, Doc Second":** Never document a feature (e.g., Fractal Squeeze, Noise Filters) in `README.md` or `history.md` until the Python logic is written, tested, and actively rejecting bad data.
2.  **Strict Schema Ingestion:** `app.py` must never silently drop fields. JSON payloads must be validated against `CENTAUR_SCHEMA.json`. Unknown or mismatched fields must be explicitly logged or rejected.
3.  **The "Fail-Loud" Integrity Gate:** Never use "graceful degradation" or "simulated fallbacks" for critical quantitative thresholds (like IV/HV or IVR). If live data is unavailable, the system must abort.
4.  **No Unverified Constants:** Constants (like `max_spread`) shared between the Hub and Engine must perfectly match.

## 🧩 Architectural Integrity
- **Junior Analyst Rule:** All new technical indicators must be vectorized in `quant_math.py` via `pandas`.
- **The Sieve Rule:** The Universal Scanner must utilize the "Broad Net → Deep Sieve" hybrid architecture.
- **Fail-Loud Mandate:** Critical API dependencies for gates must abort if simulated data is detected.
- **Senior Partner Rule:** Gemini is only for **synthesis** and **strategy**, not arithmetic.
- **Armor Rule:** Every new feature must include a capital preservation component (e.g., 30% Hard Stop mandate).

## 🤝 System Handshake: Coding Agent Model Transition
*   **Pair Programming Agent:** Claude 3.5 Sonnet (Antigravity).
*   **Intelligence Layer (Backend):** Gemini 1.5 Flash (`google-genai`).
*   **Stage 1 MCP Scanner:** Claude 3.5 Sonnet (`trading-intelligence-hub`).

*Note: The pair-programming agent has been transitioned to Sonnet. This does not change the project's architecture. The Options IQ system itself still uses Gemini 1.5 Flash for trade synthesis, and the Stage 1 MCP skill still generates the same Centaur JSON payload. All 12 Phases of history remain fully intact and operational.*
