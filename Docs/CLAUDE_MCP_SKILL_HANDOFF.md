# Claude MCP → Options IQ Gemini: Stage 1 Skill Handoff Reference

> Maintained by: Trading Intelligence Hub (Claude Code)
> Last updated: July 4, 2026 (Phase 13 — SCHEMA_CHANGE to CENTAUR_SCHEMA_v2.json)
> Purpose: Tell Gemini CLI everything it needs to know about the Stage 1 IBKR MCP pipeline so it can process the incoming JSON handoff correctly and execute Stage 2 without re-deriving context.

---

## Stage 1 Skill Funnel Reference

The pipeline uses two sequential skills in the Trading Intelligence Hub (Claude Code):

| Skill Name | Role / Action | File Path |
|---|---|---|
| **skill-ibkr-radar** | Verifies, hard-purges, and ranks candidates by IV/HV edge → outputs Top 3. | `/Users/balajik/projects/trading-intelligence-hub/skill-ibkr-radar.md` |
| **skill-directional-builder** | Enrichment (RSI, TTM Squeeze, EMA stacks) → outputs CENTAUR_SCHEMA JSON. | `/Users/balajik/projects/trading-intelligence-hub/skill-directional-builder.md` |

*   **Endpoint:** `POST http://localhost:5002/analyze/centaur`
*   **TTL:** 30 minutes (1800s) — paste the generated JSON payload within this window.

### 📐 Funnel Architecture Flowchart
```mermaid
flowchart TD
    A["Stage 0: IBKR Platform Scanner (3,700+ Stocks)"] -->|"Filtered by Settings Grid"| B["Stage 1: [skill-ibkr-radar] (5-10 'Survivors')"]
    B -->|"Sieve 1 (IVR <= 45), Sieve 2 (IV/HV 40%-100%), Sieve 4 (Volume)"| C["Stage 1.5: [skill-directional-builder] (Top 3 Finalists)"]
    C -->|"10-Step MCP Enrichment & Squeeze Verification"| D["Stage 2: Options IQ Ingestion Gate (CENTAUR_SCHEMA_v2)"]
    D -->|"POST /analyze/centaur (TTL Check, VIX regime spread check)"| E["Stage 2.5: Tradier Chain Match & Gate 1b (Liquidity Gravity)"]
    E -->|"Gemini synthesis & Trade Plan construction"| F["Stage 3: SQLite Latch & Execution (trades.db)"]
    F -->|"Delta Monitor & Gamma Surge Trailing Stops"| G["Live Position Management"]
```

---

## What Claude Does in Stage 1

Claude runs `skill-directional-builder.md` via IBKR MCP. It connects to Interactive Brokers and does the following for a single ticker:

1. Resolves IBKR contract ID via `search_contracts`
2. Pulls vol regime, IVR 52w, price snapshot via `get_price_snapshot`
3. Pulls 90+ daily OHLCV bars via `get_price_history`
4. Computes all technical indicators from that bar data (RSI 14, EMA stack, MACD, Bollinger Bands, TTM Squeeze, ATM IV daily, key levels)
5. Infers direction from 5 signals (SMA 200, YTD, avg P/C ratio, 52w range position, EMA stack) — stops and asks user if MIXED
6. Checks `get_account_positions` for existing exposure in the ticker
7. Estimates strike zone: `price × iv_daily × √28`
8. Outputs a human-readable PRE-TRADE BRIEF or FULL EXECUTION BRIEF
9. Outputs the **CENTAUR_SCHEMA_v2 JSON payload** for direct ingestion into `POST /analyze/centaur`

---

## What Claude CANNOT Do (Confirmed MCP Gaps)

These gaps are architectural — IBKR MCP is a per-ticker enrichment layer, not a scanner:

| Gap | Why | Who Fills It |
|-----|-----|-------------|
| Options chain discovery | `search_contracts(OPT)` returns the underlying STK, not individual strikes | Tradier via Gemini Stage 2 |
| Per-strike Greeks (delta, gamma, theta, vega) | Require individual OPT contract_id — not derivable from underlying | Tradier via Gemini Stage 2 |
| Earnings date | Not in any IBKR MCP snapshot field | Tradier `/markets/fundamentals/calendars` or web search |
| Open interest per strike | Returns `isValid: false` when queried on STK contract | Tradier via Gemini Stage 2 |
| Intraday option flow (today's P/C ratio) | Zero when market is closed | Available only during market hours |

**Gemini must never ask Claude to fill these gaps — they are Tradier-only.**

---

## CENTAUR_SCHEMA_v2 — Full Payload Structure

This is the exact JSON structure that `POST /analyze/centaur` (port 5002) validates. Every field name is binding — typos cause silent failures.

```json
{
  "timestamp": "2026-06-22T14:32:11Z",
  "volatility_regime": "STANDARD",
  "vix_live": 18.4,
  "direction": "BULLISH",
  "direction_source": "AUTO_INFERRED",
  "direction_signal_count": "4/5 bullish",
  "target_dte_range": [21, 35],
  "target_delta_range": [0.45, 0.60],
  "finalists": {
    "NVDA": {
      "trade_direction": "BULLISH",
      "radar_notes": "NVDA in upper 52w range, squeeze building, bullish EMA stack — directional setup confirmed.",
      "price_last": 127.40,
      "price_source": "prior_close",
      "volume_today": null,
      "avg_volume_20d_shares": 31400000,
      "range_52w_pct": 72.1,
      "range_52w_label": "UPPER_THIRD",
      "trend_200d_sma": 189.90,
      "trend_label": "UPTREND",
      "price_vs_sma200_pct": -32.9,
      "put_call_ratio_avg90d": 0.68,
      "put_call_ratio_today": null,
      "ytd_change_pct": 14.3,
      "technical": {
        "rsi_14": 52,
        "ema_stack": "BULLISH",
        "macd_histogram": "BULLISH",
        "bb_upper": 131.20,
        "bb_lower": 122.80,
        "bb_width_pct": 6.6,
        "ttm_squeeze": "FIRING",
        "rvol_mcp": null,
        "rvol_note": "MARKET CLOSED ⏳ — verify at open",
        "atr_20": 4.18,
        "nearest_resistance": 134.50,
        "nearest_support": 121.30,
        "room_to_resistance_pct": 5.6,
        "room_to_support_pct": 4.8
      },
      "volatility": {
        "iv_rank_13w": 31.2,
        "iv_rank_26w": 27.8,
        "iv_rank_52w": 29.5,
        "ivr_gate": "PASS",
        "live_atm_iv": 35.7,
        "live_30d_hv": 39.4,
        "iv_hv_ratio": 0.906,
        "iv_hv_signal": "BUYER_EDGE"
      },
      "strike_zone": {
        "expected_move_28d": 12.76,
        "atm_strike_approx": 127,
        "target_strike_zone_low": 127,
        "target_strike_zone_high": 134,
        "entry_delta_target_low": 0.45,
        "entry_delta_target_high": 0.60
      },
      "portfolio": {
        "existing_position": "long_10_shares",
        "avg_cost": 175.30,
        "unrealized_pnl": -479.30,
        "portfolio_note": "DIRECTIONAL_ADD"
      },
      "earnings": {
        "next_date": "VERIFY — not available from MCP",
        "status": "UNKNOWN — Gemini must confirm before chain resolution. TBLA rule applies."
      },
      "mcp_chain_candidate": {
        "note": "Chain resolution deferred to Options IQ Gemini Stage 2 — Tradier required",
        "occ_symbol": null,
        "contract": null,
        "bid": null,
        "ask": null,
        "bid_size": null,
        "ask_size": null,
        "open_interest": null,
        "volume": null,
        "greeks": {
          "delta": null,
          "gamma": null,
          "theta": null,
          "vega": null
        }
      }
    }
  }
}
```

---

## How `app.py /analyze/centaur` Uses Each Field

These are the exact reads performed by the endpoint (as of Phase 12). Fields not listed here are passed through to Gemini for synthesis but are not used in hard validation logic.

| Field path in JSON | What app.py does with it | Failure mode if wrong |
|---|---|---|
| `timestamp` | TTL check: rejects if `now - timestamp > 1800s` (30 min) | `PAYLOAD_EXPIRED` error → whole payload rejected |
| `volatility_regime` | Gates `max_spread`: `"HIGH-FEAR"` → 2% spread cap, else 10% | Wrong spread gate applied to chain filter |
| `finalists` | `dict.keys()[0]` — takes first ticker | Wrong ticker processed |
| `finalists[T].price_last` | Displayed as entry price anchor | Wrong strike zone reference |
| `finalists[T].technical.rsi_14` | Populates RSI field in results | RSI shows 0 or null |
| `finalists[T].technical.ttm_squeeze` | `== "FIRING"` check → `squeeze_active: True/False` | Squeeze gate always False |
| `finalists[T].technical.rvol_mcp` | `>= 1.5` check → `volume_breakout: True/False` | **Volume breakout always False** (critical — was a confirmed bug) |
| `finalists[T].trend_label` | Populates trend field | Wrong direction context |
| `finalists[T].price_vs_sma200_pct` | `> 0` check → `outperforming_sma200: True/False` | SMA outperformance always False |
| `finalists[T].volatility.iv_rank_52w` | **Hard-required numeric.** Missing/non-numeric → 400 `MISSING_IVR` (enforced independently of the jsonschema gate); value > 45 → 400 `EDGE_VIOLATION` | Payload rejected — no silent pre-verified default exists anymore |

**Fields fetched LOCALLY by app.py (do NOT include in payload):**
- `earnings_date` — fetched via `get_earnings_date(ticker)` from Tradier calendar
- `options_chain` — fetched via `get_quant_options(ticker)` from Tradier
- `quant_math` outputs (RSI verification, Fractal Squeeze, Gate 1b, Gamma Surge) — recomputed by `quant_math.py`

---

## Critical Constraints for Gemini Stage 2

### 1. Thirty-Minute TTL — Non-Negotiable
The endpoint checks `datetime.utcnow() - datetime.fromisoformat(payload["timestamp"]) > timedelta(seconds=1800)` and returns `{"error": "PAYLOAD_EXPIRED"}`. The JSON must be pasted into the Centaur ingestion UI **within 30 minutes of generation**.

If a payload is rejected due to TTL, instruct the user to re-run the skill. Do not attempt to manually edit the timestamp.

### 2. Earnings Gate Belongs to Gemini
Every Claude-generated payload has `earnings.next_date = "VERIFY — not available from MCP"`. Gemini must call Tradier's `/markets/fundamentals/calendars` or use its web search to confirm no earnings fall within the 21–35 DTE window before proceeding to chain resolution. The **TBLA rule** (Trade Before Last Announcement) applies.

### 3. Chain Resolution is Always Tradier
The `mcp_chain_candidate` block in the payload is always null. Gemini pulls the options chain via Tradier (`/markets/options/chains?symbol=TICKER&expiration=DATE&greeks=true`), selects the best expiry in the 21–35 DTE window, then filters to the 0.45–0.60 delta range.

### 4. Gate 1b Runs Locally
Liquidity Gravity (`ask_size > 3 × bid_size` with 50-contract noise filter) is evaluated by `quant_math.py` after chain pull — it is not pre-screened by Claude.

### 5. Market Closed — Re-pull Required
If `technical.rvol_mcp == null` or `technical.rvol_note` contains "MARKET CLOSED", RVOL is unconfirmed. Instruct the user to re-run the skill at market open before committing to entry.

---

## Stage 2 Execution Checklist (Gemini Owns These)

After receiving the Claude handoff payload, Gemini executes in this order:

- [ ] TTL check: payload accepted (< 5 min old)?
- [ ] Earnings gate: no earnings within 21–35 DTE? (TBLA rule)
- [ ] Chain pull: Tradier options chain for target expiry window
- [ ] Delta filter: narrow to 0.45–0.60 range
- [ ] Spread gate: `(ask - bid) / ask < 10%` (tightened to `< 2%` if `volatility_regime == "HIGH-FEAR"`)
- [ ] Gate 1b: `ask_size < 3 × bid_size` for calls — if fails, ABORT bullish entry
- [ ] Multi-expiry score: compare 2–3 nearest expiries on premium-per-delta efficiency
- [ ] P&L grid: max loss, breakeven, profit at +3%/+5%/+10% move
- [ ] Volume floor: stock volume ≥ 5M · option OI ≥ 10k
- [ ] Output: single contract recommendation with entry/target/stop/time-stop

---

## Skill Version Log

| Version | Date | Change |
|---------|------|--------|
| v1.0 | June 20, 2026 | Built — 10-step MCP pipeline, full JSON handoff block |
| v1.1 | June 22, 2026 | Schema patched: `rvol_mcp` moved into `technical` block (was silently breaking volume_breakout gate); `regime` → `volatility_regime`; added `trade_direction`, `radar_notes`, TTL warning, endpoint URL |
| v1.2 | June 26, 2026 | Integrated Self-Healing Quant Fallback in Stage 2. If Gemini is offline/busy, the backend programmatically enforces directional alignment, the Earnings Gate (TBLA rule), and RSI limits, formatting a deterministic quantitative trade plan briefing instantly. |
| v2.0 | July 4, 2026 | SCHEMA_CHANGE: Replaced raw documentation with strict `Docs/CENTAUR_SCHEMA_v2.json`. Ingest endpoint `/analyze/centaur` now actively validates against this schema using `jsonschema` and fails loud (400) if properties are missing. Added new edge gates (`iv_hv_ratio < 1.0` and `iv_rank_52w <= 45`) mapped directly to the payload validation layer. |
| v2.1 | July 6, 2026 | No schema change. Ingest hardening: missing/non-numeric `volatility.iv_rank_52w` → 400 `MISSING_IVR` (sentinel default removed; guard independent of jsonschema). `/journal/monitor` fault-isolated per row (null greeks / null last from Tradier no longer 500 the endpoint). Journal rows with `setup_context` prefixed `FWD_TEST:` are hub forward-test entries — excluded from local performance tallies. Regression suite: `test_session21_relay.py`. |
