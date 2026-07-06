# Centaur Schema & Validation Plan

**Goal:** Establish a robust, fail-safe JSON bridge between the external Claude MCP ("Radar") and the local Python/Flask Execution Engine.

## 1. The Disconnect
Currently, `quant_math.py` requires raw price arrays (`close`, `volume`) to calculate the Fractal Squeeze, RSI, and Volume Breakouts locally using `pandas`. However, the current `CENTAUR_SCHEMA.json` only passes high-level metadata (IVR, Trend). 
To satisfy the **Junior Analyst Rule** (all math runs locally in pandas) and the **Architect Rule** (preventing schema drift), we must upgrade the schema and enforce strict validation.

## 2. The Ideal JSON Payload (`CENTAUR_SCHEMA_v2.json`)
The Claude skill must output a payload that looks exactly like this. This payload provides the local engine with both the "Radar context" and the raw materials needed for `quant_math.py`.

```json
{
  "payload_timestamp": "2026-06-20T14:07:00Z",
  "volatility_regime": "STANDARD",
  "finalists": [
    {
      "ticker": "AAPL",
      "ivr": 35.5,
      "earnings_date": "2026-07-25",
      "trade_direction": "BULLISH",
      "radar_notes": "Strong call flow and IV compression detected.",
      "price_history": [
        {
          "date": "2026-06-19",
          "close": 150.25,
          "volume": 55000000
        },
        {
          "date": "2026-06-18",
          "close": 149.80,
          "volume": 48000000
        }
        // Needs at least 60-200 days of history for quant_math.py
      ]
    }
  ]
}
```

## 3. The Validation Strategy (The "Gatekeeper")
When the Flask backend (`app.py`) receives this JSON, it must NOT blindly accept it. We need to implement a strict gatekeeper (using `pydantic` or robust dictionary checking) before it ever touches `quant_math.py`.

Here is what we must validate:

### A. The TTL (Time-To-Live) Check
*   **Rule:** The `payload_timestamp` must be compared against the local server time.
*   **Threshold:** If the payload is older than **5 minutes**, the request is rejected with a `408 Request Timeout` or `400 Bad Request`.
*   **Why:** Options order books and prices move fast. We cannot execute trades based on a radar scan that is 20 minutes old.

### B. Type and Key Enforcement (Preventing Drift)
*   **Rule:** Every key in the schema must be exactly present. 
*   **Handling:** If Claude hallucinates a key (e.g., outputs `implVol` instead of `ivr`), the system must explicitly reject the payload rather than silently failing downstream with a `KeyError`.

### C. Data Array Sufficiency
*   **Rule:** The `price_history` array must be checked for minimum length.
*   **Threshold:** `len(price_history) >= 60`. 
*   **Why:** `quant_math.py` requires at least 60 days to calculate the `bbw_percentile` (Bollinger Band Squeeze). If Claude only sends 5 days of data, the math module will return garbage.

### D. The Liquidity Gravity "Noise" Filter (Gate 1b Update)
*   **Rule:** In `quant_math.py`, we need to update `calculate_liquidity_gravity(bid_size, ask_size)` to include a minimum contract threshold.
*   **Threshold:** Only trigger the 3x block if `ask_size > 50` or `bid_size > 50`.
*   **Why:** A bid/ask of `10` vs `35` is a 3x difference, but it's just market maker noise. We only care about real institutional walls.

## 4. Next Implementation Steps for the Other Model
When handing this off to another Gemini model or agent, ask them to:
1.  **Update `app.py`:** Create a new endpoint/function that ingests this JSON and applies the TTL and Schema validations.
2.  **Refactor `quant_math.py`:** Update `calculate_liquidity_gravity` to include the `min_contract_size` noise filter.
3.  **Update `CENTAUR_SCHEMA.json`:** Overwrite the current file with the upgraded `v2` schema layout shown above.
