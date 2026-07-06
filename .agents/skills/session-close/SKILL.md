---
name: session-close
description: Executes the strict 10-step Session Close Protocol to lock in all architectural, testing, and documentation changes before ending the session. Trigger this when the user says "close session", "session ending", or similar.
---

# Session Close Protocol

When triggered, you MUST systematically execute the following 10 steps to securely lock in the session state. Do not skip any files. Use your file editing tools to update the documents based on the work performed during this session.

1. **`history.md`**: Summarize all code, architectural changes, and trade results. Log a new Phase if applicable. Note any refined backtest findings (e.g., edge concentration, regime risks).
2. **`gemini.md`**: Update core architecture docs. Explicitly document any new strict validation rules (e.g., `jsonschema` validation) or Fail Loud mechanics introduced.
3. **`handoff_summary.md`**: Generate a fresh synchronization report for external LLM guidance, detailing what was fixed, built, or walked back (e.g., kinetic timing proxy vs. core IV/HV pricing).
4. **`KNOWN_ISSUES.md`**: Record new technical debt, dead API tokens (e.g., Tradier), or bugs discovered. Apply the `[SCHEMA_CHANGE]` tag under the stability log if the JSON schema was updated.
5. **`README.md`**: Update features or setup instructions if new modules, backtesters, or gateways were added. Use grounded terminology.
6. **`AUDIT.md`**: Ensure the "Pillars of Truth" reflect new logic. Walk back any unverified fixes to `UNVERIFIED` status pending live testing, and update the global audit date.
7. **`database.py` / Trade Logs**: Verify if any manual IBKR syncs or new trades were executed. If none, state that it was skipped.
8. **`Docs/CLAUDE_MCP_SKILL_HANDOFF.md`**: If `app.py /analyze/centaur`, `quant_math.py`, or the Claude skill schema changed — update the payload structure, mapping table, and bump the version log.
9. **Contract Version Check**: Verify if `Docs/CENTAUR_SCHEMA_v2.json` changed. If it did, ensure it is logged in `KNOWN_ISSUES.md` (as per Step 4).
10. **Auto-Generate State Handoff**: Use the `run_command` tool to execute `python3 scripts/generate_handoff.py`. This will compile the fresh `history.md`, `KNOWN_ISSUES.md`, and `AUDIT.md` into a single, unified `STATE_HANDOFF.md` file.

**Completion**: Once all 10 steps are complete, output a clean summary to the user confirming exactly what was locked in, and declare the session officially closed.
