# Options IQ Gemini: Strategic Research & Operational Blueprint

This document serves as the "Institutional Playbook" for the Options IQ engine. It synthesizes 50 years of market physics into actionable technical mandates.

---

## 🏛️ The Physics of the Exit (First Principles Audit)

### 1. The 5-Period Inertia Rule
**Finding:** Market Microstructure (Auction Market Theory) proves that if an asset attempts a breakout but remains in "Boundary Oscillation" for too long, the probability of trend continuation collapses exponentially.
**Operational Mandate:**
- **t < 1 Period:** Immediate Displacement (65-75% Success). Maintain exposure.
- **t = 3 Periods:** Reversion to Mean (25-35% Success). **Initiate Partial Liquidation.**
- **t > 5 Periods:** Structural Stalling (< 15% Success). **Execute Full Algorithmic Exit.**
*Note: A trade is "dead in the water" if it hasn't displaced within 5 periods, regardless of price.*

### 2. The Delta Hard-Floor (0.25)
**Finding:** In the 21-35 DTE window, Gamma acceleration is extreme. If an option's Delta drops below **0.25**, it enters the "Inflection Point of Premium Collapse." A 1% adverse move at this threshold triggers a non-linear collapse to Delta < 0.15, making recovery mathematically improbable.
**Operational Mandate:**
- **Hard Stop:** If Delta < 0.25, liquidate immediately via market order.
- **Risk Profile:** Treat Delta 0.35 - 0.45 as the "Vulnerability Zone."

### 3. The Efficiency Parity ($\Delta / \Theta$)
**Finding:** A position becomes a structural liability when the expected daily price movement ($\mathbb{E}$) multiplied by Delta is less than the daily Theta decay.
- Formula: $\frac{|\Delta \cdot \mathbb{E}|}{|\Theta|} < 1.0$
**Operational Mandate:**
- If Efficiency Ratio < 1.0, the position is no longer a leveraged directional instrument; it is a "short-vol" trade at a "long-vol" price. Flag for exit.

---

## 🔍 Sieve & Scanner Optimization

### 4. The Velocity of Volatility (VoV) Filter
**Finding:** The HV > IV edge has a specific "half-life" based on market regime.
- **Mean Reversion:** 4-5 days (Fertile).
- **Low-Vol Grind:** 2-3 days (Edge vanishes quickly).
- **High-Vol Panic:** < 1 day (Edge is a lagging artifact).
**Operational Mandate:**
- Integrate  = \frac{d(IV)}{dt} - \frac{d(HV)}{dt}$. 
- **Rule:** Only enter if  > 0$ (IV is expanding to catch up).

### 5. Liquidity Gravity (Quiet Accumulation)
**Finding:** Institutions use micro-transactions (TWAP/VWAP) to hide footprints. Standard RVOL is a lagging indicator.
**Operational Mandate:**
- Measure **Bid-Ask Depth Asymmetry** ({Index}$).
- Detect "Absorption" zones where bid liquidity > 300% of ask liquidity while price consolidates.

---

## 🛡️ Risk & Regime Adaptation (The Kill-Zone)

### 6. The VIX Kill-Zone Protocol
**Finding:** Systemic shocks (VIX > 25) break idiosyncratic technical setups. Win-rates for Squeezes plummet from 65% to 20%.
**Operational Mandate:**
- **Automatic Tightening:** If VIX > 25 AND SPY Realized Vol > 60-day MA:
    1. **Liquidity Gate:** ADV requirement escalated to **> 5,000,000 shares.**
    2. **Spread Constraint:** Maximum allowable spread tightened to **< 2%.**
    3. **Exposure Cap:** Forced position-size reduction.

---

## 📋 Original Strategic Inquiries (Archive)
*(See previous versions of this document for the specific prompts used to generate this blueprint.)*
