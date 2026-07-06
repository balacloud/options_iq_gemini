# Options IQ Gemini — Fable 5 Review

*Reviewed at the Alex bar. Covers: architecture/docs (gemini.md, AUDIT.md, PROTOCOL.md, KNOWN_ISSUES.md, history.md) and code (app.py, quant_math.py). Includes a dedicated first-principles assessment.*

## GOOD

**Architecture / Docs**
* Documentation discipline is genuinely rare for a solo project — PROTOCOL.md session rituals, AUDIT.md with dated severities, history.md with reasoning per phase, and a prior external review tracked to explicit closure.
* The funnel shape is sound engineering — cheap vectorized math first, expensive LLM last, quota-aware caching, broad screening upstream / chain resolution local. The "Junior Analyst → Senior Partner" split is the right instinct.
* Honest loss logging — history.md records AEVA +50%, DE −37%, AVGO −36%, DOW −35%, PLTR −65%, MARA −58% with quant lessons attached. Recording your own failures with causes is the single best habit in this repo.
* Rejection telemetry ("70 checked, 70 failed OI, 63 failed Delta" instead of a bare 404) is a real feedback loop, correctly built.
* The deterministic fallback concept — degrading to pure math when Gemini is down instead of dying — is the correct resilience posture.

**Code**
* `quant_math.py` is clean and correct. HV via log returns × √252 is the standard institutional calc. The BBW-percentile squeeze (percentile < 10 over 60 days) self-normalizes across tickers — better than a fixed BBW threshold.
* Most Session 5 fixes are still live — Gamma Surge state preservation, the null-response fix, the HWM check, the Centaur MarketData bypass. (One is regressed — see BAD #1.)
* `get_quant_options` gate composition (OI > 500, spread < max, delta 0.45–0.60, gravity, per-gate failure counters, efficiency sort) is well built and matches gemini.md's stated logic exactly.
* Hygiene: stripped API keys, scoped CORS, global JSON error handler, ISO-8601 handling, state persisted to SQLite.

## BAD

1. **REGRESSION — the "Fail-Loud Scanner" was silently deleted. (Critical)** Git confirms it: commit bddc106 (Phase 11) contained a SIMULATION_MODE_ACTIVE abort — the verified fix for a prior review's Issue 2. It's gone from the current tree; an orphaned variable (spy_vol, assigned and never used) is the only trace. Since the MarketData token is exhausted (per Known Issues), the Universal Scanner's two volatility sieves — the system's entire stated edge — now run on hardcoded simulated numbers (IVR always 22.5). AUDIT.md's own Pillar 1 asks "does the scanner abort if data is simulated?" — the answer is no, and the most recent audit missed it.

2. **The TBLA earnings gate has never been able to fire. (Critical)** The code checks for an event field equal to the literal string "earnings"; Tradier's actual response never contains that literal (it's a descriptive string like "Q2 2026 Earnings Release"). The function always returns "EARNINGS_UNKNOWN", and the code explicitly does not veto on unknown — so the earnings gate has been structurally unreachable the entire time, on both the primary and fallback paths. Known Issues logged this as "resolved" on July 1 — it wasn't; only a placeholder string was added, not a working date parse.

3. **`/analyze/centaur` validates nothing.** No schema check, no type check, no rejection of unknown fields. This directly answers the cross-repo coordination question: the upstream skill's `risk_flags[]`, `dual_signal_conflict`, `options_liquidity_proxy`, and `iv_rank_source` fields are silently dropped — accepted, parsed, and never read. Worse: `iv_hv_ratio` — the core edge metric — arrives in every payload and is never read by anything in the engine. A payload missing fields entirely also sails through and produces a confident-looking analysis from defaults.

4. **Trade direction from the handoff is ignored.** The centaur path pulls calls and puts sorted by efficiency and hands the top 5 to Gemini regardless of the payload's declared direction. The dumb fallback path actually filters by trend — meaning the "smart" LLM path has a weaker gate than the deterministic one. Nothing stops the system pitching a put against a bullish setup.

5. **No local IVR gate on the live path.** The engine trusts the upstream IVR value with no verification, and if the field is missing it defaults to a value that reads as "verified." One of the two stated pillars of the whole system exists only in a different repo, enforced by an LLM skill, never checked here.

6. **TTL check has a timezone hole.** A naive (no-offset) timestamp is compared against local time, not UTC — on a US-Pacific machine a naive-UTC timestamp reads as hours in the future, elapsed_seconds goes negative, and the payload never expires. No rejection of future timestamps either.

7. **The "50-contract noise filter" is documentation fiction.** Three docs describe a noise floor on Gate 1b Liquidity Gravity; the code has none. At the sizes actually seen (bid_size=1, ask_size=4), the "gravity" signal is one resting retail order — exactly the noise the documented filter was supposed to ignore.

8. **"Fractal Squeeze" has no fractal.** Docs describe daily + weekly squeeze confirmation; the code only ever computes daily. No weekly-timeframe call exists anywhere. Branding, not implementation.

9. **Senior Partner Rule violated on the primary path.** Gemini is asked to produce Entry/Target/Stop numbers directly in the prompt — that's arithmetic, delegated to an LLM, on numbers a human will type into a broker. The fallback computes these in Python instead, so primary and fallback can output different numbers for the same trade.

10. **Fallback still recommends counter-trend trades.** When no options match the trend direction, the fallback swaps in the unfiltered list and still produces a full Buy-to-Open plan, just with a warning line prepended.

11. **Stale/contradictory docs and schema.** The repo-root CENTAUR_SCHEMA.json is a dead v1 shape that would crash ingestion if actually used. Three different documents give three different answers on whether MarketData.app is still in the stack. The handoff doc states two different TTLs (5 min in one place, 30 min everywhere else — the exact stale-summary trap this project already flags in its own memory). Several "implemented" checklist items (multi-expiry scoring, P&L grid, a volume/OI floor) don't exist in the code.

12. **Known Issues verification:** the MarketData quota issue is still live and now worse (it silently poisons the scanner instead of failing loud); the "TBLA bypass resolved" entry is false; the roadmap's "add unit tests for quant_math.py" is still undone — the only test files are 4-line scratch scripts.

13. **Smaller defects:** Gemini's response cache is keyed by ticker only, so a centaur-mode result can be served to a plain `/analyze` call and vice versa; the VIX Kill-Zone silently defaults to inert when the VIX fetch fails (which it usually does); a background poll endpoint has a side effect (writes to SQLite on every GET); a shared telemetry counter has a race condition across threads; an off-by-one on the IVR boundary (45 itself fails instead of passing); and a long list of thresholds (3× gravity ratio, RVOL 1.5, 0.70 surge trigger, 10% trail, 50%TP/30%SL) with no documented calibration rationale anywhere.

## IMPROVEMENTS

**Architecture/Docs, priority order:** 
1. Restore the fail-loud abort in the universal scanner — one function, stops fabricated picks today.
2. Delete/regenerate the dead schema file and add real validation to `/analyze/centaur`, with an explicit documented policy on unknown fields.
3. Resolve the three-way MarketData contradiction across docs.
4. Purge fictional features from the docs (noise filter, weekly squeeze, "type validations," the wrong TTL line) — implement them or remove the claim.

**Code, priority order:** 
1. Enforce direction in the centaur path — filter to calls/puts by the payload's declared direction before ranking (~5 lines).
2. Enforce IVR and IV/HV locally with a hard gate, don't just trust the upstream value.
3. Fix the earnings-date parser against Tradier's actual response shape, and until fixed, stop emitting the "EARNINGS_UNKNOWN" text and require manual confirmation instead.
4. Move Trade Plan arithmetic out of the LLM prompt into Python, matching the fallback.
5. Harden the TTL check to require timezone-aware timestamps and reject negative elapsed time.
6. Key the response cache by (ticker, mode).
7. Actually write the unit tests already on the roadmap.

## FIRST-PRINCIPLES ASSESSMENT

The single most important fact: **the core edge has never been backtested — anywhere.** No historical simulation, no expectancy study of "buy 21–35 DTE, 0.45–0.60 delta debit when IV/HV < 1.0 and IVR ≤ 45" exists in this project. A prior review cleared the system for a 30-sample paper run; it never happened. The only outcome evidence is six live paper trades: one +50% win and five losses (−37%, −36%, −35%, −65%, −58%) — a realized 1-and-5 record with negative expectancy, where the two worst losses blew straight through the "non-negotiable" 30% hard stop because nothing mechanically enforces an exit — it's a UI warning, not a trigger. Until the edge is validated against history, "will this system find winning trades" is unanswerable, and the current small-sample answer is no.

On the edge itself: `IV/HV < 1.0` is a real, theoretically respectable idea — the inversion of the volatility risk premium. But there's an adverse-selection trap the docs never confront: IV sits below trailing HV most often right after a big move already happened — 30-day trailing HV is inflated by a past event while the market correctly prices a calmer future. That's precisely the failure signature of DE, AVGO, and DOW in this project's own loss log. This doesn't mean the edge is fake — it means the IV/HV band is the one hypothesis here genuinely worth a real backtest, and it's never gotten one. Meanwhile: `iv_hv_ratio` arrives in every payload and the engine never reads it.

**Genuinely load-bearing (keep these):**

* **The liquidity gates** — OI > 500, spread < 10%, delta 0.45–0.60, 21–35 DTE. Boring, real, grounded in microstructure: spread is a tax paid twice, OI is exit liquidity at the horizon, and this delta/DTE combination is the standard debit-buyer compromise between theta bleed and leverage.
* **IV/HV + IVR ≤ 45, conditionally.** The only mathematically-stated edge with a real theoretical basis — but currently enforced nowhere the engine actually controls (simulated in the scanner, trusted-not-verified in the live path). Load-bearing in design, load-free in code.
* **Hard-stop discipline in concept.** Capital preservation on long premium is correct thinking — decay on a losing long option accelerates toward zero. The problem is enforcement: two positions blew through the stop anyway.

**Decorative complexity / unverified assumptions dressed as rigor:**

* **"Liquidity Gravity (Gate 1b)."** Top-of-book displayed size at one instant is one of the noisiest signals in modern options markets — algorithmic, refreshed in milliseconds, often deliberately hidden, and meaningless after hours (the project's own capabilities doc says so, then the history log celebrates a gravity rejection computed on an after-hours book). No citation, no calibration, no backtest, and the documented noise floor was never even built.
* **VIX Kill-Zone.** In practice it never activates (the VIX fetch typically fails and silently defaults to a "calm" reading), and if it ever did fire, its condition (tight spreads required exactly when VIX is high and spreads are naturally widest) guarantees zero candidates. It's a shutdown switch cosplaying as a filter — the honest version is one line: if VIX > 25, stand down.
* **Gamma Surge trailing stop.** Every parameter is arbitrary and uncalibrated, attached to the least-evidenced part of the system, managing exits via mark-price noise on wide-spread contracts — while the actual record shows exits are the real unsolved problem. This project's own history explicitly states "complexity is the enemy of execution," which argues directly against this feature as built.

**Bottom line.** The skeleton is sound and genuinely time-tested: buy liquid, defined-risk, moderate-delta debit options in a confirmed trend when volatility is cheap by both relative and historical measures, and cut losers mechanically. That's a legitimate buyer's framework. But as it actually runs today, both volatility pillars are respectively simulated and delegated, the earnings gate is unreachable, direction isn't enforced, and the stop is a UI badge — so what actually executes is "buy the most delta-efficient liquid contract 21–35 DTE and hope." The engineering effort going into Gravity/Kill-Zone/Surge/Fractal should redirect to the two things that would actually answer your question: (1) restore and enforce the IV/HV and IVR gates in code the engine itself controls, and (2) run the backtest — even a crude one over 2–3 years — before another dollar of capital, paper or real. Right now the rigor lives in the documents, not the execution path, and the live record is 1 win, 5 losses.


## CENTAUR_SCHEMA_v2 Contract Audit — Hub Emits vs. Gemini Consumes

*Source-verified against `skill-options-directional-builder.md` (hub, JSON template) and `app.py` lines 145-228, 402-457, 679-793 (`analyze_centaur`, `get_quant_options`, `analyze_options_with_gemini`). Not a re-statement of the two prior Fable reviews — this is a direct line-by-line trace.*

### Top-level payload fields
| Field | Used by Gemini? | Where / What happens |
| :--- | :--- | :--- |
| `timestamp` | ✅ Used | TTL check (line 692-710) — but has the timezone hole flagged in the Gemini review. |
| `volatility_regime` | ✅ Used | Sets max_spread (0.02 vs 0.10) at line 732-733. The one top-level field that actually changes engine behavior. |
| `vix_live` | ❌ Ignored | The regime label is used; the raw VIX number itself is never read. |
| `direction` | ❌ Ignored | Not referenced anywhere in `analyze_centaur`. All 8 signals of hub direction-inference have zero effect on what's pitched. |
| `direction_source`, `direction_signal_count` | ❌ Ignored | Same — never read. |
| `target_dte_range` | ❌ Ignored (redundant) | `get_quant_options` hardcodes 21 <= dte <= 35 independently. |
| `target_delta_range` | ❌ Ignored (redundant) | Same pattern — hardcoded 0.45 <= delta <= 0.60. |

### Per-finalist top-level fields
| Field | Used by Gemini? | Where / What happens |
| :--- | :--- | :--- |
| `trade_direction` | ❌ Ignored | `get_quant_options` returns calls and puts sorted by efficiency with no direction filter. Confirms the Gemini review's finding #4 exactly. |
| `radar_notes` | ❌ Ignored | Never read. The one-sentence human-readable synthesis the skill works to produce never reaches the prompt. |
| `price_last`, `price_source` | ✅ Used | `price_last` is the fallback price source (line 725) if a fresh MCP-verified one isn't needed; used. |
| `volume_today`, `avg_volume_20d_shares` | ❌ Ignored | Not read. Gemini has its own RVOL path via `technical.rvol_mcp` instead. |
| `range_52w_pct`, `range_52w_label` | ❌ Ignored | Never read — the 52-week range context is dropped entirely. |
| `trend_label` | ✅ Used | Read directly (line 750) as `technicals["trend"]`, goes into the prompt. |
| `price_vs_sma200_pct` | ✅ Used | Read (line 752) to set `outperforming` bool in the prompt. |
| `put_call_ratio_avg90d`, `put_call_ratio_today` | ❌ Ignored | Never read. |
| `ytd_change_pct` | ❌ Ignored | Never read. |
| `options_liquidity_proxy{...}` | ❌ Ignored — by design | The hub's own skill text says this is "a proxy, not the definitive check". Gemini re-verifies liquidity itself via the live Tradier chain. |
| `risk_flags[]`, `dual_signal_conflict` | ❌ Ignored | This one is a real gap. They were meant to inform synthesis but are silently dropped. |
| `iv_rank_source` | ❌ Ignored | Brand new field (added this session) — expected to be unused for now. |
| `mcp_chain_candidate{...}` | N/A — never populated | Hub sends this as null placeholders by design. Gemini correctly re-pulls the chain itself. |
| `earnings.next_date`, `earnings.status` | N/A — correct by design | Hub defers the earnings gate to Gemini. Gemini re-derives earnings independently, but its implementation is broken. |
| `portfolio{...}` | ❌ Ignored | Real gap. A directional-add or hedge situation is invisible to the trade decision. |
| `strike_zone{...}` | ❌ Ignored | Hub computes an expected-move-based target zone; never read. Redundant rather than dangerous. |

### `technical{}` block
| Field | Used by Gemini? | Where |
| :--- | :--- | :--- |
| `rsi_14` | ✅ Used | Line 749, goes into the prompt. |
| `ttm_squeeze` | ✅ Used | Line 751 → `is_compressed` bool, drives the "COILED SPRING" flag in the prompt. |
| `rvol_mcp` | ✅ Used | Line 753 → `volume_breakout` bool. |
| `ema_stack`, `macd_histogram` | ❌ Ignored | Trend and Momentum context dropped. |
| `bb_upper`, `bb_lower`, `bb_width_pct` | ❌ Ignored | Redundant with Gemini's own squeeze read via `ttm_squeeze`. |
| `atr_20` | ❌ Ignored | No ATR-based context for the "30% decay stop" Gemini is asked to compute. |
| `nearest_resistance`, `nearest_support`, `room_to_resistance_pct`, `room_to_support_pct` | ❌ Ignored | All S/R context from the chart-read pipeline is computed and then discarded. |

### `volatility{}` block
| Field | Used by Gemini? | Where |
| :--- | :--- | :--- |
| `iv_rank_52w` | ⚠️ Used, but not gated | Pulled into `iv_rank`; passed to the prompt as a number to display, not a threshold to enforce. |
| `iv_rank_13w`, `iv_rank_26w`, `iv_rank_source` | ❌ Ignored | Never read. |
| `ivr_gate` | ❌ Ignored | The hub already computed the gate verdict; Gemini re-derives its own (weaker) version instead. |
| `live_atm_iv`, `live_30d_hv` | ❌ Ignored | Never read. |
| `iv_hv_ratio` | ❌ Ignored — this is the big one | The number that is the system's stated mathematical edge (IV/HV < 1.0). It arrives in every payload and is never referenced. |
| `iv_hv_signal` | ❌ Ignored | Same — the plain-English verdict on the core edge, unused. |

### What this actually shows
Out of roughly 30 fields the hub computes and ships, 7 are used, ~5 are correctly unused by design, and ~18 are silently dropped that were meant to inform the trade decision — including the two most important ones: the core volatility edge (`iv_hv_ratio`) and the trade's own declared direction (`trade_direction`).

The practical effect: a debit call can be recommended against a bearish 8-signal read, a position can be added to on top of an existing directional bet with no warning, and the number that mathematically defines "why buy this option at all" never enters the LLM's context.

### Recommended fix order (cheapest + highest-impact first)
1. **Filter candidates by `trade_direction` before ranking** (~5 lines) — closes the "put pitched against a bullish setup" risk.
2. **Wire `iv_hv_ratio` into the prompt and add a hard local gate** — the core edge should be enforced, not displayed. If `iv_hv_ratio >= 1.0`, don't call Gemini at all — return a stand-down with the reason.
3. **Wire `portfolio` in** — prevents an invisible directional-add.
4. **Make the `IVR ≤45` check an actual reject**, not just a display number.
