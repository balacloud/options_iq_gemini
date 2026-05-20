# Options IQ Gemini: Operational Protocols

This document defines the standard operating procedures for initiating and concluding a session with the Gemini CLI.

## 🏁 Session Start Protocol
When starting a new session, follow these steps to ensure the engine context is fully loaded:

1.  **Load Context:** Invoke `gemini.md` first.
2.  **Verify State:** Verify if the backend (Port 5002) and frontend (Port 5175) are responsive.
3.  **Restore Memory:** Review `history.md` for the latest Phase updates.
4.  **Sync Progress:** Check `KNOWN_ISSUES.md` and `README.md` for any pending architectural flags.

## 🛑 Session Close Protocol
Before ending a session, ensure the system state is preserved. Every "Close" command must update the following stack:

1.  **`history.md`**: Summarize all code, architectural changes, and trade results (Phase-based).
2.  **`gemini.md`**: Update core architecture and API endpoints to the "latest stable."
3.  **`KNOWN_ISSUES.md`**: Record new technical debt, API status, or bugs discovered.
4.  **`README.md`**: Update features or setup instructions if new modules were added.
5.  **`AUDIT.md`**: Ensure the "Pillars of Truth" reflect new logic (e.g., Sieve changes).
6.  **`database.py` / Trade Logs**: Verify all manual IBKR syncs are persistent.

## 🧩 Architectural Integrity
- **Junior Analyst Rule:** All new technical indicators must be vectorized in `quant_math.py` via `pandas`.
- **The Sieve Rule:** The Universal Scanner must utilize the "Broad Net → Deep Sieve" hybrid architecture.
- **Fail-Safe Rule:** Critical API dependencies (e.g., MarketData) must have a simulation fallback to prevent scanner blackout.
- **Senior Partner Rule:** Gemini is only for **synthesis** and **strategy**, not arithmetic.
- **Armor Rule:** Every new feature must include a capital preservation component (e.g., 30% Hard Stop mandate).
