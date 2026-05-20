# Options IQ Gemini: Known Issues & Technical Debt

## 🛑 Active Issues
1.  **CORS Masking:** Backend 500 errors often appear as "CORS Blocks" in the browser console. Always check `backend.log` if a connection fails.
2.  **JSON Serialization:** Calculations from `numpy` / `pandas` must be explicitly cast to native Python types (float, bool) before being sent via `jsonify`.
3.  **MarketData API Quota:** The current token (`VV9ERk1hajNq`) is exhausted. The system is currently running in **Simulation Fallback Mode** for automated scans, but **Centaur Handoff** is now available for manual verified entries.
4.  **The Desert Spread:** Mid/Small-cap technical leads (e.g., ERIC, BN) are passing stock volume gates but failing local options precision gates due to wide spreads (>10%) and low OI.
5.  **Port Conflicts:** Port 5002 can be "sticky." Use `./stop.sh` which employs `kill -9`.

## 📈 Roadmap & Technical Debt
1.  **Gamma Velocity:** Refine the trailing stop logic to include the rate-of-change of Gamma.
2.  **Order Flow Heatmap:** Integrate Time & Sales data to visualize "Liquidity Gravity" over time.
3.  **Unit Tests:** Coverage for `quant_math.py` is needed to ensure indicator accuracy.

## 🛡️ Stability Log
- **May 17, 2026 (Phase 11):** Launched **Centaur Handoff**. Solved the IV Gap by allowing manual "IBKR Verified" status to bypass local simulation.
- **May 17, 2026 (Phase 11):** Implemented **Liquidity Gravity (Gate 1b)**. System now rejects setups facing massive Supply/Demand walls.
- **May 17, 2026 (Phase 11):** Launched **Gamma Surge Trailing Stops**. Open positions now automatically transition to 10% trailing stops when Delta > 0.70.
- **May 15, 2026 (Phase 10):** Integrated **VIX Kill-Zone** protocol. Dynamic liquidity gates now respond to systemic market fear ($VIX > 25).
