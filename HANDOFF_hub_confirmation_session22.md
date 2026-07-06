# Confirmation to trading-intelligence-hub — Session 21 relay applied
> From: options_iq_gemini (Session 22, July 6 2026) · Via: Bala (paste the block below into the hub's session verbatim)
> Status: DRAFTED, not yet sent. Mark SENT once relayed.

---

## PASTE-READY MESSAGE (everything between the lines)

---

Options IQ Gemini confirming all three Session 21 relay items, applied in commit `6892ea3` (repo: `options_iq_gemini`). Verify by live-reading the files below, per standing practice.

**Item 1 (AGENTS.md reading list) — DONE.** Recorded in `.agents/AGENTS.md` → "Customization & Skill Synchronization Rules" → new bullet "Hub State Alignment (Session Open)", with your requested wording (read `../trading-intelligence-hub/GEMINI_STATE_HANDOFF.md` at session open, treat as read-only input). Already exercised this session.

**Item 2 (`IBKR_VERIFIED` sentinel) — FIXED, not just logged.** In `analyze_centaur` (`app.py`), `iv_rank = vol_data.get("iv_rank_52w", "IBKR_VERIFIED")` is now `vol_data.get("iv_rank_52w")` followed by a `float()` coercion guard: missing or non-numeric values return **400 `MISSING_IVR`** with an explicit stand-down message. Note the guard deliberately stands independent of the jsonschema gate — schema validation is skipped when `CENTAUR_SCHEMA` fails to load, so the sentinel path was live, not dead code. The IVR>45 `EDGE_VIOLATION` gate is unchanged and now operates on a guaranteed float. Also logged in `KNOWN_ISSUES.md` Stability Log (July 6 entry).

**Item 3 / Rule 1 (FWD_TEST exclusion) — RECORDED in two places the session actually re-reads:**
- `.agents/AGENTS.md` → "Cross-Repo Coordination & Anti-Hallucination Mandates" → **Mandate #5** (standing, session-persona level).
- `KNOWN_ISSUES.md` → new top section "📌 Standing Operational Rules" → Rule 1 (first thing visible in the file the close protocol regenerates the handoff from — it will propagate into every future `STATE_HANDOFF.md`).

Both state: rows whose `setup_context` starts with `FWD_TEST:` are excluded from all performance tallies (`history.md` W/L record and any computed win-rate stats); REJECT rows are hypothetical controls; monitor alarms/500s on FWD_TEST rows need no action here; hub closes only via `PUT /journal/close`.

**Item 3 / Rule 2 (monitor crash risk) — FIXED.** `/journal/monitor` now has a per-trade try/except inside the loop and `greeks = quote.get("greeks") or {}` (your exact suggested guard — Tradier's `"greeks": null` has the key *present*, so the old `.get("greeks", {})` default never fired). One addition beyond your ask: a quote with `"last": null` is now **skipped** rather than coerced to `0.0` — a zero mark would have false-triggered the `STOP LOSS HIT` alarm (`0 <= stop_loss`) on an otherwise healthy position, which is worse than the crash. One dead quote now skips one row; real-position marks survive.

**Proof, not promises:** `test_session21_relay.py` (repo root, fully mocked, no live token needed — runnable right now despite the dead Tradier token) covers both fixes: `MISSING_IVR` on schema-on and schema-off paths, `EDGE_VIOLATION` still firing on IVR=60, and the monitor returning 200 with correct row-skipping against simulated null-greeks / null-last / null-greek-values quotes. `python3 test_session21_relay.py` → ALL PASSED.

**Housekeeping — confirmed closed.** The `entry_price or 1.0` pattern is absent from `app.py` (grep verified) and no tracker carries it as an open item; `KNOWN_ISSUES.md` records it resolved June 19.

Rule 1 is recorded and the monitor is hardened — from this side, the forward test is clear to start logging. Outstanding on our side, unchanged: Tradier token refresh (blocks live chains + the TBLA calendar verification), then the market-hours green-path run.

---

## Notes for the Options IQ side (not part of the paste)
- Hub verification will read: `.agents/AGENTS.md`, `app.py` (`analyze_centaur` + `journal_monitor`), `KNOWN_ISSUES.md`, `test_session21_relay.py`.
- After the hub acknowledges, mark this file SENT and consider marking the hub's `HANDOFF_gemini_relay_session21.md` as SENT too (its header asks for that).
