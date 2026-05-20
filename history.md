# Options IQ Gemini: Architectural History & Strategic Reasoning

## Phase 1: The Foundation (Options Discovery Engine)
- **Goal:** Build a high-precision discovery engine for single-legged directional plays.
- **Reasoning:** Use "Gate Logic" (Liquidity, Probability, Efficiency) to filter the noise.
- **Decision:** Flask backend, Tradier API, Gemini 1.5 Flash for qualitative synthesis.

## Phase 2: Professionalization (The Bloomberg UI)
- **Goal:** Move from console logs to a high-contrast, data-rich dashboard.
- **Reasoning:** In quantitative trading, data visualization is as important as the data itself.
- **Decision:** React + Vite, Recharts for P/L visualization, and a "Stats HUD" with pulsing volatility alerts.

## Phase 3: The "Armor Upgrades" (Capital Preservation)
- **Goal:** Reduce false signals and protect against "Hidden Traps" (IV Crush, Trend Divergence).
- **Reasoning:** Complexity is the enemy of execution. We focused on "Armor" over adding more strategies.
## Phase 4: The Institutional Refactor (Efficiency & Quota Optimization)
- **Goal:** Scalability and high-frequency discovery within free tier limits.
- **Decision:** The **"Executive Review" model**.
    - **Optimization:** Refactored the Market Scanner to skip Gemini. It now runs exclusively on `quant_math.py` using vectorized `pandas` operations.
    - **UX:** One-click scanning for dozens of tickers with instant results. Detailed "Partner Analysis" (Gemini) is now triggered only on-demand for specific leads.
    - **Robustness:** Cast all NumPy math outputs to native Python types for JSON stability; hardened process termination with `kill -9` protocols.
- **Persona:** Formally codified the **"30-Year Quant Veteran"** persona to ensure maximum skepticism and First Principles reasoning in the Intelligence layer.

## Phase 5: Institutional Conviction & Watchlist Lockdown
- **Goal:** Filter for institutional conviction and standardize the high-performance watchlist.
- **Key Decisions:**
    1. **Institutional Watchlist Lockdown:** Standardized the scanner to exactly 10 high-liquidity tickers (`SPY`, `QQQ`, `IWM`, `TLT`, `AAPL`, `MSFT`, `AMZN`, `NVDA`, `TSLA`, `AMD`) to ensure data consistency and reliability.
    2. **Relative Strength (RS) vs. SPY:** Added an outperformance filter. The system now validates if a ticker is exhibiting "Alpha" by beating the SPY benchmark over a 60-day window.
    3. **Volume Conviction (Volume Breakout):** Implemented a volume gate (current volume > 150% of 20-day average) to distinguish between noise and institutional positioning.
    4. **Intelligence Logic Refinement:** Gemini is now explicitly instructed to treat RS and Volume as macro-confirmations of the Trend, and to use IV Rank strictly as a pricing metric (cheap vs. expensive) rather than a momentum signal.
    5. **UI/UX Hardening:** Implemented empty-state safety in the backend scanner to gracefully handle manually cleared watchlists in the UI.

## Phase 6: The Operational Ledger & Education Layer
- **Goal:** Close the loop between trade discovery, execution tracking, and trader education.
- **Key Decisions:**
    1. **The "Moment of Truth" (Close Position Workflow):** Implemented a full-stack workflow to close paper trades. The system now records exit prices and calculates final P/L percentages, providing a definitive feedback loop for the "Gate Logic."
    2. **The "Volatility Tax" (Trade Education):** Added a visual education layer to the Trade Ticket. It breaks down the "physics" of the trade: Risk/Reward, Strike Zones, and Breakeven math.
    3. **Strategy Reinforcement:** Used the Education layer to reinforce capital preservation strategies, specifically highlighting the "Volatility Tax" to justify our 50% Take-Profit target.
    4. **Unified Dashboard:** Integrated the Trade Ledger directly into the main Dashboard with a real-time refresh mechanism, ensuring the trader always knows their current exposure and performance.
    5. **UI Hardening:** Resolved a critical crash regression in the `TradeTicket` component by implementing conditional rendering for tickers with zero quantitative candidates. The system now gracefully informs the user instead of crashing.

## Phase 9: Manual Synchronization & Performance Calibration
- **Goal:** Align the local paper trading ledger with real-world execution data from IBKR.
- **Key Decisions:**
    1. **Ledger Purge:** Implemented a `delete_all_trades` function to allow for a clean slate, removing stale or experimental entries (e.g., AMD).
    2. **Post-Trade Logging:** Added `log_completed_trade` to support the entry of trades executed on external platforms.
    3. **The AEVA Milestone:** Successfully logged the AEVA Jun18'26 20 Call trade (Entry: 2.63, Exit: 3.95). This represents a **50.19% P/L** gain, validating the "Gate Logic" efficiency targets.
    4. **Performance Reality Check (DE):** Logged the DE Jun18'26 580 Call trade (Entry: 30.10, Exit: 18.90). This resulted in a **-37.21% P/L** loss. 
        - *Quant Lesson:* Highlighted the risk of holding directional plays during trend breakdowns. Reinforced the 30% Hard Stop mandate.
    5. **Universal Discovery (AVGO):** Successfully utilized the Universal Scanner (with Simulation Fallback) to identify AVGO as a high-conviction Bullish lead.
        - *Execution:* Logged AVGO Jun18'26 430 Call (Entry: 26.90). Target: 40.35 (50% TP). Stop: 18.83 (30% SL).
    6. **Context Preservation:** Recorded the AEVA and DE trades with institutional context to maintain a high-signal audit trail.

## Phase 11: The Gamma Surge & Liquidity Gravity
- **Goal:** Transition from static discovery to dynamic execution monitoring and hybrid data verification.
- **Key Decisions:**
    1. **Gamma Surge Trailing Stops:** Upgraded the backend to track "High Water Marks" for open positions. When Delta exceeds 0.70, the system activates "Surge Mode" and enforces a 10% trailing stop to capture maximum structural acceleration.
    2. **Liquidity Gravity Indicator (Gate 1b):** Implemented a new math layer in `quant_math.py` to detect order book asymmetry. The system now rejects Bullish setups facing a "Supply Wall" (Ask Size > 3x Bid Size) and vice versa, solving the "Empty Spread" trap.
    3. **The Centaur Handoff UI:** Launched a specialized workflow in the frontend to bridge the IV Gap. Traders can now flag tickers as "IBKR Verified," bypassing local IV simulation and focusing the engine exclusively on technical compression timing (Squeeze/RVOL).
    4. **Database Persistence:** Hardened the trade ledger to store dynamic surge states and high water marks, ensuring continuity across server restarts.
    5. **Institutional Labeling:** Integrated "Centaur" and "Gamma Surge" status badges into the Trade Ticket and Ledger for real-time institutional-grade feedback.
    6. **Performance Reality Check (AVGO/DOW):** Reconciled the ledger with the latest IBKR execution data.
        - **AVGO Jun18'26 430 Call:** Closed at **17.25** (Entry: 26.90). Result: **-35.87% P/L** loss.
        - **DOW Jun18'26 37.5 Call:** Logged at **1.80** (Entry: 2.75). Result: **-34.55% P/L** loss.
        - *Quant Lesson:* Both trades were executed during a systemic trend breakdown. While the "Gate Logic" identified the squeeze, the macro "Inertia" failed to displace. This reinforces the **0.25 Delta Hard-Stop** and the **VIX Kill-Zone** mandates as non-negotiable filters for Phase 12.
    7. **System Maintenance:** Injected `datetime.now()` into the Gemini prompt to ensure all generated memos and audit trails utilize the correct system date (Fixes cosmetic "date drift").
    8. **Code Review Remediation (Session 5):** Hardened the engine based on external audit findings.
        - **Critical Fix:** Resolved Gamma Surge state destruction bug in trade updates.
        - **Critical Fix:** Implemented "Fail Loud" logic in Universal Scanner to abort on IV API exhaustion.
        - **Reliability:** Standardized RVOL definitions (20-day Tradier) and added null-safety to Tradier option chain parsing.
        - **Centaur Upgrade:** Functionalized Centaur Mode to actively bypass IV fetching and redirect LLM focus to timing.
        - **Integrity:** Fixed HWM baseline reset bug and documented the Gamma Surge one-way latch.
    9. **Liquidity Failure Investigation (The Desert Spread):** Conducted a deep-dive audit of four Centaur leads (ERIC, BN, HST, FIGS). 
        - **Finding:** All four technical leads were rejected by the local engine due to wide spreads (>10%) and low Open Interest (<500).
        - **Conclusion:** Identified a mismatch between "Broad Net" IBKR settings and "High Precision" local execution gates. Proposed a pivot to "High-Fidelity" liquidity settings (5M+ ADV, 10k+ Option Volume).
