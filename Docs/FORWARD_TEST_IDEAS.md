# Rapid Forward Testing Scaling Ideas
> **Date:** July 11, 2026
> **Purpose:** Strategies to rapidly scale the forward test to 300+ trades in a few weeks without compromising statistical integrity.

### 1. Time Expansion: The "Time-Machine" Playback (High Rigor)
Instead of waiting for real-time days to pass, build a **Historical Playback Injector**. 
*   **The Idea:** Pick a recent 3-month window (e.g., Feb 2026 to May 2026). Script the Hub to pull the historical IBKR arrays for those days and generate `CENTAUR_SCHEMA` payloads exactly as it would today. 
*   **Execution:** Feed these payloads into `POST /analyze/centaur`, mocking the system clock. The exact production code (Gate 1b, Sieve 3, Delta/Theta ranks) runs against the historical chain.
*   **Why it works:** It acts exactly like a forward test because the gates are locked and blind to the future, but generates 300 "live" trades in 2 hours instead of 4 months.

### 2. Depth Expansion: Multi-Tranching the Chain
Currently, the pipeline selects the single *best* option contract (e.g., Delta closest to 0.50, highest efficiency).
*   **The Idea:** For every underlying stock that passes the Hub's radar, log multiple variations of the trade.
*   **Execution:** If `AAPL` passes, instead of just taking the 28-DTE 0.50 Delta call, log:
    *   `FWD_TEST:SURVIVOR|DTE-21`
    *   `FWD_TEST:SURVIVOR|DTE-35`
    *   `FWD_TEST:SURVIVOR|DELTA-0.45`
    *   `FWD_TEST:SURVIVOR|DELTA-0.60`
*   **Why it works:** This instantly multiplies the yield by 4x. One underlying signal becomes 4 distinct option trades in the journal, allowing simultaneous testing of which DTE/Delta combo performs best.

### 3. Width Expansion: Lowering the "Liquidity Lock" for a B-Tier Group
Gate 1 (Liquidity Lock) requires 5M daily stock volume and 10k option volume. This filters out 90% of the market.
*   **The Idea:** Create a secondary tier of the forward test that relaxes the volume constraints. 
*   **Execution:** The Hub sends payloads for the Russell 2000 or mid-caps, tagged as `FWD_TEST:B_TIER|...`. Accept 1M stock volume and 2k option volume, but keep strict Squeeze and IV limits intact.
*   **Why it works:** Vastly increases the candidate pool and answers a critical quant question: *Does the edge rely on mega-cap liquidity, or does the math hold up on smaller, choppier names?*

### 4. Control Group Saturation: Aggressive "Reject" Logging
The Hub mentioned logging "up to 3 near-miss rejects" as a control group. We can remove that cap entirely.
*   **The Idea:** If 300 rows are needed to prove strict gates matter, the fastest way to get data is to log the trades that *fail* the gates.
*   **Execution:** Have the Hub pass the top 30 setups from the IBKR scanner every day, regardless of whether they fail Sieve 3 or IVR thresholds. Ingest them as `FWD_TEST:REJECT|FAILED_SQUEEZE`, `FWD_TEST:REJECT|FAILED_IVR`, etc.
*   **Why it works:** Hits 300 rows in 10 days. If the "Survivors" drastically outperform the "Rejects", there is statistically significant proof that the system's discrimination works.

### 5. Frequency Expansion: Intraday Slicing
Instead of evaluating the market once per day:
*   **The Idea:** Run the Hub's scanner and Centaur ingestion every 2 hours (e.g., 10 AM, 12 PM, 2 PM). 
*   **Execution:** A setup that fails the Squeeze metric at 10 AM might perfectly compress by 2 PM. A spread that is too wide at the open might tighten by lunch. 
*   **Why it works:** Multiplies daily throughput and tests if the system works better when executing intraday momentum versus EOD accumulation.
