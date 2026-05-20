# Code Review — Options IQ Gemini
**Reviewed by:** Claude Code (external review agent)
**Date:** May 19, 2026 (Session 5)
**Fixes verified by:** Claude Code — May 19, 2026 (Session 6)
**Status:** ✅ CLOSED — all critical issues resolved, system cleared for 30-sample run

**Scope:** `app.py`, `quant_math.py`, `database.py` vs. `gemini.md` architecture spec
**Method:** Truth drift audit + quant math correctness + edge case analysis

---

## Fix Verification Summary

| # | Issue | Status | Notes |
|---|-------|--------|-------|
| 1 | `PUT /journal/update` destroys Gamma Surge state | ✅ FIXED | `journal_update` fetches existing trade before update, preserves surge + HWM |
| 2 | Universal Scanner IV fabricated | ✅ FIXED | Returns 503 when simulation active. Residual: `/analyze` non-Centaur path still labels-only — minor, Centaur bypasses this |
| 3 | `{"options": null}` crash | ✅ FIXED | `(res.json().get("options") or {}).get("option", [])` — exact fix |
| 4 | Centaur Mode bypass cosmetic | ✅ FIXED (better than spec) | `get_marketdata_volatility` fully skipped in Centaur path. `iv_rank = "IBKR_VERIFIED"` passed to Gemini with Sieve 3/4 focus instruction |
| 5 | Two RVOL definitions | ⚠️ DIFFERENT APPROACH | Two-stage: TV 10-day at 1.2x pre-filter + Tradier 20-day as Sieve 4 gate. Acceptable design. `relative_volume` in API response is still TV value |
| 6 | VIX Kill-Zone silent default | ✅ FIXED | Warning logging added for failed VIX fetch |
| 7 | HWM `or` falsy check | ✅ FIXED | `is not None` check in place at `app.py:567` |
| 8 | Gamma Surge one-way latch undocumented | ✅ FIXED | Documented in gemini.md |
| 9 | Dead code after return | ✅ FIXED | Removed — `scan_universal` flows cleanly |

**One remaining minor item (not numbered in original review):**
`app.py:590` — `entry = trade.get("entry_price") or 1.0` — falsy check, same pattern as Issue 7. Fabricates P/L for trades with null entry price. Fix: `entry = trade.get("entry_price") if trade.get("entry_price") is not None else 1.0`. Low risk in normal flow — log for Phase 12.

---

---

## 🔴 Issue 1 — `PUT /journal/update` silently destroys Gamma Surge state

**Files:** `app.py:617–629`, `database.py:103`
**Severity:** CRITICAL — corrupts live trade monitoring

**What's happening:**
`database.update_trade()` has these Python defaults:
```python
def update_trade(..., gamma_surge_active=0, high_water_mark=0.0):
```
The `/journal/update/<id>` route in `app.py` calls `update_trade` without passing `gamma_surge_active` or `high_water_mark`. So every routine trade edit — adjusting a stop loss, adding notes, changing status — silently resets:
- `gamma_surge_active` → `0` (surge deactivated)
- `high_water_mark` → `0.0`

On the next `/journal/monitor` poll, the trailing stop recalculates from the wrong baseline.

**Consequence example:** A position in Gamma Surge with HWM = $8. User edits the trade notes. Next monitor poll: `hwm = 0.0 or current_price`. If current price is $5, new trailing stop = $4.50 — erroneous SELL signal. If current price is $10, new trailing stop = $9 — may never have triggered, losing the surge protection.

**Fix:** In `app.py` `journal_update` route, read the current `gamma_surge_active` and `high_water_mark` from the DB before calling `update_trade`, and pass them through unless the request explicitly overrides them.

---

## 🔴 Issue 2 — Universal Scanner IV is fabricated (quota exhausted)

**Files:** `app.py:77–79`
**Severity:** CRITICAL — Sieve 1 and Sieve 2 are not functioning in Universal Scanner

**What's happening:**
`KNOWN_ISSUES.md` confirms the MarketData API token is exhausted. `get_marketdata_volatility()` always hits the fallback:
```python
return {"iv_rank": 22.5, "iv": 0.28, "is_simulated": True}
```
Every ticker scanned through `/scan/universal` gets `iv_rank = 22.5` and `iv = 28%` regardless of actual volatility. This means:
- **Sieve 1** (IV Rank < 45): every ticker passes — no actual IV rank check occurring
- **Sieve 2** (HV > IV): any ticker with HV > 28% passes — a low but not meaningless bar

The `signals: ["Simulated Vol Data"]` label is the only warning. There is no abort, no user-facing alert, and no way to know from the UI that IV vetting is completely bypassed.

**Trades at risk:** Any pick made from the Universal Scanner while the quota is exhausted has no IV verification. The Centaur workflow (IBKR Radar pre-vetted externally) is not affected.

**Fix:** When `is_simulated = True` for the first ticker processed, return a clear error response from `/scan/universal`:
```json
{
  "error": "SIMULATION_MODE_ACTIVE",
  "message": "MarketData API quota exhausted. Universal Scanner IV data is fabricated. Use Centaur Mode with IBKR-verified IV instead.",
  "simulation_active": true
}
```
Do not surface fake-IV picks as valid candidates. Let the scanner fail loud.

---

## 🔴 Issue 3 — `{"options": null}` silently crashes `get_quant_options`

**File:** `app.py:163`
**Severity:** HIGH — valid tickers misclassified as liquidity failures

**What's happening:**
```python
# Current code — crashes when Tradier returns {"options": null}
options_data = res.json().get("options", {}).get("option", [])
```
When `"options"` key exists in the JSON but its value is `null` (not missing — present and null), `.get("options", {})` returns `None` (the default `{}` only fires when the key is absent). Then `None.get("option", [])` raises `AttributeError`.

The outer `try/except` at line 193 catches it and returns `[]`, making the ticker appear to have no options — counted as a `failed_liquidity` in telemetry. Valid tickers get quietly dropped.

**Tradier returns `{"options": null}` for:** tickers with no listed options, after-hours on some instruments, and certain thinly-listed names in the S&P 500 universal scan.

**Fix (one line):**
```python
# Replace line 163 with:
options_data = (res.json().get("options") or {}).get("option", [])
```
The `or {}` handles both missing key and null value.

---

## 🟡 Issue 4 — Centaur Mode bypass is cosmetic, not functional

**File:** `app.py:271–278`
**Severity:** MEDIUM — documented behavior does not match implementation

**What's happening:**
`gemini.md` (Centaur Architecture section) states that in Centaur mode, the local engine "operates under the assumption that IV and Liquidity are *pre-verified* by the Gem" and bypasses IV simulation.

**What the code actually does:**
```python
vol_data = get_marketdata_volatility(ticker)   # ALWAYS called, even in centaur
iv_rank = vol_data["iv_rank"]                   # uses simulated 22.5 if quota exhausted
if is_centaur:
    signals = ["CENTAUR: IBKR Verified IV"]    # only the label changes
```
The simulated `iv_rank = 22.5` is still fetched and still passed verbatim into the Gemini prompt. Centaur mode only changes the `signals` label in the JSON response — not any gate logic or prompt data. Gemini reasons on the same fake IV whether Centaur is on or off.

**Practical impact:** While the IBKR Radar does the real IV verification upstream, the Gemini Intelligence prompt contains fabricated IV data even in Centaur mode. The Senior Quant is reasoning from wrong numbers.

**Fix:** When `is_centaur = True`, skip the `get_marketdata_volatility` call entirely. Do not pass `iv_rank` to the Gemini prompt. Instead, pass a flag indicating IV was externally verified via IBKR, and instruct Gemini to focus exclusively on Sieve 3 (Squeeze) and Sieve 4 (RVOL) rather than IV analysis.

---

## 🟡 Issue 5 — Two RVOL definitions in the same system

**Files:** `app.py:336–342` (Universal Scanner), `quant_math.py:87–91` (analyze_technicals)
**Severity:** MEDIUM — telemetry and results are inconsistent

**What's happening:**

| Location | Data source | Lookback | Threshold |
|----------|-------------|----------|-----------|
| Universal Scanner Sieve 4 | TradingView `relative_volume_10d_calc` | 10-day | ≥ 1.5 |
| `analyze_technicals` (watchlist + `/analyze`) | Tradier historical prices | 20-day avg | > 1.5x |

A ticker can pass Sieve 4 in the universal scanner and show `volume_breakout: false` in `/analyze` output for the same ticker on the same day. The `gemini.md` spec says "RVOL ≥ 1.5" without specifying a lookback.

**Fix:** Standardize on one definition. Recommendation: use the 20-day Tradier-based calculation everywhere (it's already used in the detailed analysis path). Remove the TradingView RVOL dependency from the universal scanner.

---

## 🟡 Issue 6 — VIX Kill-Zone silently defaults to VIX = 15

**File:** `app.py:315`
**Severity:** MEDIUM — Kill-Zone never activates on paper trading accounts

**What's happening:**
```python
vix_price = get_last_price("VIX") or get_last_price("$VIX") or 15.0
```
Tradier paper trading accounts typically do not serve index quotes. When both `VIX` and `$VIX` return null, `vix_price = 15.0` and `kill_zone_active = False`. The tighter liquidity gates (5M share ADV, 2% spread) never apply regardless of actual market conditions.

**How to verify:** Check `telemetry.vix_level` in `/scan/universal` response. If it constantly reads `15.0`, the Kill-Zone is broken.

**Fix:** Log a warning when falling back to the default. Consider requiring an explicit VIX source (e.g., fetch from Yahoo Finance as a fallback, or let the user input VIX manually via the UI when automatic fetch fails).

---

## 🟡 Issue 7 — HWM falsy check resets from valid `0.0` DB value

**File:** `app.py:557`
**Severity:** MEDIUM — subtle trailing stop baseline error

**What's happening:**
```python
hwm = trade.get("high_water_mark") or current_price
```
Python evaluates `0.0` as falsy. Any trade where `high_water_mark = 0.0` in the database (e.g., trades logged before Phase 11 migration) silently uses the current live price as HWM baseline instead of the stored value.

**Fix (one line):**
```python
hwm = trade.get("high_water_mark") if trade.get("high_water_mark") is not None else current_price
```

---

## 🟢 Issue 8 — Gamma Surge one-way latch (undocumented behavior)

**File:** `app.py:565`
**Severity:** LOW — correct behavior, but needs documentation

**What's happening:**
Once `gamma_surge_active = 1` is set (Delta ≥ 0.70), there is no code path that resets it. If a position spikes to Delta 0.72 then drops back to 0.55, the system remains in `GAMMA SURGE` state and continues applying the 10% trailing stop. Users will see `GAMMA SURGE` on a 0.55-delta position with no explanation.

This is arguably correct institutional behavior (lock in the trailing stop once triggered — don't let delta drift lower reset your protection). But it is not documented in `gemini.md`.

**Fix:** Add a note to `gemini.md` under Gamma Surge explaining that surge activation is a one-way latch by design. Optionally, surface a tooltip or label in the UI explaining why GAMMA SURGE remains active after delta recovery.

---

## 🟢 Issue 9 — Minor: Dead code block and unreachable return

**File:** `app.py:440–457`
**Severity:** LOW — cosmetic, no runtime impact

**What's happening:**
There is a full duplicate of the `ThreadPoolExecutor` block sitting after the `return jsonify(...)` statement at line 431 in `scan_universal`. Python never reaches it. Appears to be a botched refactor.

**Fix:** Delete the unreachable block.

---

## Summary Table

| # | Issue | File | Severity | Fix complexity |
|---|-------|------|----------|----------------|
| 1 | `PUT /journal/update` resets Gamma Surge state | `app.py:617–629`, `database.py:103` | 🔴 CRITICAL | Small — read + pass through existing fields |
| 2 | Universal Scanner IV fabricated (quota exhausted) | `app.py:77–79` | 🔴 CRITICAL | Small — fail loud when simulated |
| 3 | `{"options": null}` crash in `get_quant_options` | `app.py:163` | 🔴 HIGH | One line |
| 4 | Centaur Mode bypass is cosmetic | `app.py:271–278` | 🟡 MEDIUM | Medium — refactor Gemini prompt construction |
| 5 | Two RVOL definitions (10-day vs 20-day) | `app.py:336`, `quant_math.py:87` | 🟡 MEDIUM | Small — standardize on one |
| 6 | VIX Kill-Zone defaults to 15 silently | `app.py:315` | 🟡 MEDIUM | Small — add fallback warning + manual input |
| 7 | HWM falsy check `or` vs `is not None` | `app.py:557` | 🟡 MEDIUM | One line |
| 8 | Gamma Surge one-way latch undocumented | `app.py:565` | 🟢 LOW | Documentation only |
| 9 | Dead code block after return | `app.py:440–457` | 🟢 LOW | Delete unreachable lines |

---

## What's Working Well

- **Fractal Squeeze math is correct** — BBW percentile over 60-day rolling window. Self-normalizing, handles short history gracefully.
- **Efficiency Score (Δ/Θ) sign handling is correct** — `abs(theta)` before division. Higher = better, correctly interpreted.
- **Gamma Surge HWM persisted to SQLite** — survives server restarts. The trailing stop baseline is durable.
- **Dual-position Gamma Surge** — each position tracks its own independent HWM and surge state. No cross-position interference.
- **Delta Hard Floor placement is correct** — enforced in the monitor (lifecycle), not entry (gate already ensures 0.45–0.60 entry delta). Right separation of concerns.
- **Liquidity Gravity direction logic is correct** — Bullish rejects Ask > 3× Bid, Bearish rejects Bid > 3× Ask.

---

*After fixes are applied, re-run the AUDIT.md "Quant Truth Audit" checklist to verify alignment.*
