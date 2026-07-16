"""Session 21 relay regression tests (July 6, 2026). No network / live token needed.

Covers:
  - Relay item 2: missing/non-numeric iv_rank_52w fails loud (MISSING_IVR),
    on both the schema-validated and schema-unavailable paths.
  - Relay item 3 / Rule 2: /journal/monitor survives Tradier "greeks": null and
    "last": null quotes — one dead quote skips one row instead of 500ing all marks.

Run:  python3 test_session21_relay.py
"""

def run_monitor_test():
    import sys, types
    from unittest.mock import patch

    sys.path.insert(0, "/Users/balajik/projects/options_iq_gemini")
    import app as appmod

    TRADES = [
        {"id": 1, "ticker": "AAA", "occ_symbol": "AAA260717C00010000", "status": "OPEN",
         "contract_details": "AAA Jul17 10C", "entry_price": 1.0, "stop_loss": 0.7,
         "high_water_mark": None, "gamma_surge_active": 0, "timestamp": "2026-07-01 10:00:00"},
        {"id": 2, "ticker": "BBB", "occ_symbol": "BBB260717C00010000", "status": "OPEN",
         "contract_details": "BBB Jul17 10C", "entry_price": 1.0, "stop_loss": 0.7,
         "high_water_mark": None, "gamma_surge_active": 0, "timestamp": "2026-07-01 10:00:00"},
        {"id": 3, "ticker": "CCC", "occ_symbol": "CCC260717C00010000", "status": "OPEN",
         "contract_details": "CCC Jul17 10C", "entry_price": 1.0, "stop_loss": 0.7,
         "high_water_mark": None, "gamma_surge_active": 0, "timestamp": "2026-07-01 10:00:00"},
        {"id": 4, "ticker": "DDD", "occ_symbol": "DDD260717C00010000", "status": "OPEN",
         "contract_details": "DDD Jul17 10C", "entry_price": 1.0, "stop_loss": 0.7,
         "high_water_mark": None, "gamma_surge_active": 0, "timestamp": "2026-07-01 10:00:00"},
    ]

    QUOTES = [
        {"symbol": "AAA260717C00010000", "last": 1.5,
         "greeks": {"delta": 0.55, "theta": -0.02}},
        {"symbol": "BBB260717C00010000", "last": 1.2, "greeks": None},          # null greeks
        {"symbol": "CCC260717C00010000", "last": None,                            # null last
         "greeks": {"delta": 0.50, "theta": -0.03}},
        {"symbol": "DDD260717C00010000", "last": 0.9,
         "greeks": {"delta": None, "theta": None}},                               # null values
    ]

    class FakeResp:
        status_code = 200
        def json(self):
            return {"quotes": {"quote": QUOTES}}

    with patch.object(appmod.database, "get_trade_history", return_value=TRADES), \
         patch.object(appmod.database, "update_gamma_surge_state", lambda *a, **k: None), \
         patch.object(appmod.requests, "get", return_value=FakeResp()):
        client = appmod.app.test_client()
        resp = client.get("/journal/monitor")
        print("HTTP", resp.status_code)
        rows = resp.get_json()
        assert resp.status_code == 200, f"expected 200, got {resp.status_code}: {rows}"
        ids = sorted(r["id"] for r in rows)
        print("rows returned for trade ids:", ids)
        assert ids == [1, 2, 4], f"expected [1, 2, 4] (CCC skipped), got {ids}"
        b = next(r for r in rows if r["id"] == 2)
        assert b["delta"] == 0 and b["health_status"] == "KILL SWITCH", b
        a = next(r for r in rows if r["id"] == 1)
        assert a["health_status"] in ("HEALTHY",), a
        assert not any(r["id"] == 3 for r in rows), "null-last row must be skipped, not marked 0.0"
        print("PASS: monitor survives null greeks, null greek values, and skips null last")


def run_missing_ivr_test():
    import sys
    from datetime import datetime, timezone
    from unittest.mock import patch

    sys.path.insert(0, "/Users/balajik/projects/options_iq_gemini")
    import app as appmod

    def payload(iv_rank=None, include_ivr=False):
        vol = {"iv_hv_ratio": 60.0}
        if include_ivr:
            vol["iv_rank_52w"] = iv_rank
        return {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "volatility_regime": "STANDARD",
            "direction": "BULLISH",
            "target_dte_range": [21, 35],
            "target_delta_range": [0.45, 0.60],
            "finalists": {
                "TEST": {
                    "trade_direction": "BULLISH", "price_last": 100.0,
                    "trend_label": "UPTREND",
                    "technical": {"rsi_14": 55.0},
                    "volatility": vol,
                    "portfolio": {"existing_position": False, "portfolio_note": "none"},
                    "earnings": {"next_earnings_date": None},
                }
            },
        }

    FAKE_OPTIONS = [{"type": "CALL", "symbol": "TEST260731C00100000", "strike": 100,
                     "bid": 1.0, "ask": 1.05, "delta": 0.5, "theta": -0.02,
                     "efficiency": 25.0, "expiry": "2026-07-31", "oi": 1000}]

    client = appmod.app.test_client()

    with patch.object(appmod, "get_quant_options", return_value=(FAKE_OPTIONS, {"total": 10})), \
         patch.object(appmod, "get_earnings_date", return_value="EARNINGS_UNKNOWN"):

        # Path A: schema active, iv_rank_52w absent -> SCHEMA_VIOLATION
        r = client.post("/analyze/centaur", json=payload(include_ivr=False))
        print("A:", r.status_code, r.get_json().get("error"))
        assert r.status_code == 400 and r.get_json()["error"] == "SCHEMA_VIOLATION"

        # Path B: schema unavailable, iv_rank_52w absent -> MISSING_IVR (new guard)
        with patch.object(appmod, "CENTAUR_SCHEMA", None):
            r = client.post("/analyze/centaur", json=payload(include_ivr=False))
            print("B:", r.status_code, r.get_json().get("error"))
            assert r.status_code == 400 and r.get_json()["error"] == "MISSING_IVR"

            # Path C: schema unavailable, IVR=60 -> EDGE_VIOLATION
            r = client.post("/analyze/centaur", json=payload(iv_rank=60, include_ivr=True))
            print("C:", r.status_code, r.get_json().get("error"))
            assert r.status_code == 400 and r.get_json()["error"] == "EDGE_VIOLATION"

    print("PASS: missing IVR fails loud on both schema and no-schema paths; >45 gate intact")


if __name__ == "__main__":
    run_monitor_test()
    run_missing_ivr_test()
    print("ALL SESSION 21 RELAY TESTS PASSED")
