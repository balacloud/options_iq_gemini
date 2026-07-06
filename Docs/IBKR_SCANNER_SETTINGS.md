# IBKR MultiSort Option Scanner Configuration

This document records the verified, quantitative settings for the Stage 1 Interactive Brokers (IBKR) scanner. These filters serve as the primary screen to narrow down the ~3,700 stock universe to highly liquid, low-volatility candidates suitable for long directional options (Calls/Puts, 21–35 DTE).

---

## 📊 Scanner Settings Grid

Configure these fields exactly as written to ensure proper calibration:

| Parameter | IBKR Field Setting | Direction/Dropdown | Quant Mandate & Reasoning |
| :--- | :--- | :--- | :--- |
| **Average Option Volume** | `> 10.00 K` | No Preference | **Gate 1 (Liquidity):** Limits options chains to those with high institutional depth and tight spreads. |
| **Average Volume ($)** | `100.00 M to 53.38 B` | No Preference | **Stock Liquidity:** Ensures daily stock transaction value is at least $100M, filtering out illiquid penny stocks while fully including active megacaps. |
| **Options Implied Volatility** | `0.03 to 0.50` | Higher Values / **Important** | **Volatility Cap (Decimal):** Maps to 3% to 50% IV. Avoids dead assets while protecting against post-earnings IV crush. |
| **IV / Historical Vol %** | `40.00 to 100.00 %` | No Preference | **Sieve 2 (Volatility Mismatch):** Mandates options are cheap relative to historical moves, with a 40% safety floor against stale data. |
| **52-Week IV Rank** | `0.00 to 45.00 %` | No Preference | **Volatility Cyclicality:** Ensures current IV is in the lower half of its annual range to prevent entering at volatility peaks. |
| **Current Option Volume** | `1.00 K to 7.91 M` | No Preference | **Liquidity Depth:** Practically unlimited upper ceiling, permitting hyper-liquid option chains. |
| **Put/Call Volume Ratio** | `0.00 to 1.68` | No Preference | **Tail-Risk Filter (Raw Ratio):** Excludes assets experiencing extreme bearish panic or heavy hedge flows. |
| **Market Capitalization** | `≥ 1,000 M` | No Preference | **Micro-Cap Gate (Session 11):** Eliminates sub-$1B names at source. Low-price micro-caps slip through the $100M dollar-volume floor (e.g., a $2 stock needs 50M shares/day). Wide bid-ask spreads on their chains make the 21–35 DTE exit unreliable. Without this, Gate A in skill-ibkr-radar runs as a compensating patch; with it, Gate A is a backstop. |
| **Option Open Interest** | `≥ 500` | No Preference | **28-Day Exit Liquidity (DTE-horizon gate):** Average option volume measures daily flow; OI measures standing inventory — contracts available to trade over the full hold. A chain can spike volume on one day but have no real market depth. OI ≥ 500 at the ATM strike ensures you can exit in 4 weeks, not just enter today. |

---

## 🧠 First-Principles Quant Log (Calibration History)

### 1. Implied Volatility Scaling Corrected (June 2026)
* **Initial Setting:** `0.00 to 0.07`
* **Finding:** The scanner expected raw decimal entries rather than percentage integers. `0.07` restricted the scanner to options with < 7% IV, filtering out 99.9% of viable equities. 
* **Adjustment:** Adjusted range to `0.03 to 0.50` (3% to 50% IV). Setting the ceiling to `0.50` protects long premium buyers from theta-heavy, expensive option chains.

### 2. Stock Liquidity Switched to Dollar Volume (June 2026)
* **Initial Setting:** `4.87 M to 10.00 M` (share volume).
* **Finding:** Capping stock volume at `10.00 M` shares excluded heavily traded megacaps (NVDA, TSLA, AAPL). Additionally, share volume is a poor proxy for liquidity because a low-priced stock (e.g. $1.50) trading 2M shares ($3M value) has far worse liquidity than a high-priced stock (e.g. $100) trading 2M shares ($200M value).
* **Adjustment:** Changed parameter to `Average Volume ($)` with a range of `100.00 M to 53.38 B`. This guarantees institutional capital presence ($100M/day minimum transaction size) and includes megacaps.

### 3. Option Volume Ceiling Removed (June 2026)
* **Initial Setting:** `1.00 K to 13.34 K`
* **Finding:** Capping daily option volume at 13.34K contracts filtered out active chains.
* **Adjustment:** Expanded range to `1.00 K to 7.91 M` to allow highly active options chains with the tightest spreads.

### 5. Market Capitalization Floor Added (June 2026)
* **Initial Setting:** Not present.
* **Finding (Session 11):** ONDS ($84M market cap, IV 263%) appeared in scan results despite the $100M dollar-volume floor. Low-price micro-caps slip through because the dollar-volume filter is share-count based — a $2 stock needs 50M shares/day to hit $100M, which is rare. Gate A was added to `skill-ibkr-radar.md` as a compensating patch.
* **Adjustment:** Added Market Capitalization ≥ $1B directly in the scanner. This makes Gate A a safety backstop rather than the primary catch, and eliminates the class of names (thin options OI, wide spreads) that cannot support a reliable 21–35 DTE exit.
are yo
### 6. Option Open Interest Floor Added (June 2026)
* **Initial Setting:** Not present. Only "Average Option Volume" and "Current Option Volume" were present (both measure daily flow, not standing inventory).
* **Finding:** The 21–35 DTE time horizon (source: `gemini.md` line 15) requires exit liquidity over a 4-week hold, not just entry liquidity today. A chain can spike in daily volume on a news day but have low OI, meaning no real market depth 3 weeks later at exit.
* **Adjustment:** Added Option Open Interest ≥ 500. Threshold set conservatively to retain liquid smaller-cap names (HIVE, LUNR, POET all qualify). Can be raised to 1,000 if exit-liquidity issues appear in paper trading.

### 4. IV/HV Ratio Floor Lowered to 40% (June 2026)
* **Initial Setting:** `65.00 to 100.00 %`
* **Finding:** A lower IV/HV ratio represents a larger quantitative edge for debit option buyers (buying underpriced options). Capping the floor at 65% artificially excluded high-edge setups (e.g. IV/HV of 45% or 50%).
* **Adjustment:** Set the range to `40.00 to 100.00 %`. The 40% floor acts as a safety shield against stale data or illiquid anomalies where the pricing is disconnected from reality.
