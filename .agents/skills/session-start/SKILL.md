---
name: session-start
description: Executes the Session Start Protocol to initialize the context and read the unified state handoff. Trigger this when the user says "start session", "wake up", or similar.
---

# Session Start Protocol

When triggered, you MUST execute the following initialization routine to seamlessly pick up where the last session left off:

1. **Read the Source of Truth**: Immediately use the `view_file` tool to read `STATE_HANDOFF.md` in the root directory. Do not guess the project state.
2. **Check for Roadblocks**: Analyze Section 2 of `STATE_HANDOFF.md` for any Active Issues (e.g., expired Tradier or MarketData API tokens) and alert the user if critical dependencies are dead.
3. **Acknowledge Phase**: Briefly summarize to the user what Phase we are in (from Section 1) and what the verification state is (from Section 3).
4. **Environment Check**: Ask the user if the backend (Port 5002) and frontend (Port 5175) servers are currently running, or if they need you to start them.

**Completion**: End your turn by confirming the system state is loaded and asking the user what the primary target is for today's session.
