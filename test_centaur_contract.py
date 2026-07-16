import pytest
from unittest.mock import patch
from app import app  # adjust import to match actual app factory/instance
from datetime import datetime, timezone

FIXTURE_PAYLOAD = {
    "timestamp": "2026-07-04T18:00:00Z",
    "volatility_regime": "STANDARD",
    "vix_live": 14.2,
    "direction": "BEARISH",
    "direction_source": "AUTO_INFERRED",
    "direction_signal_count": "5 bullish / 3 bearish out of 8 scored",
    "target_dte_range": [21, 35],
    "target_delta_range": [0.45, 0.60],
    "finalists": {
        "TEST": {
            "trade_direction": "BEARISH",
            "radar_notes": "Test fixture — bearish setup, cheap vol.",
            "price_last": 100.0,
            "price_source": "live_tick",
            "volume_today": 1200000,
            "avg_volume_20d_shares": 900000,
            "range_52w_pct": 22.0,
            "range_52w_label": "LOWER_THIRD",
            "trend_200d_sma": 108.0,
            "trend_label": "DOWNTREND",
            "price_vs_sma200_pct": -7.4,
            "put_call_ratio_avg90d": 1.4,
            "put_call_ratio_today": 1.6,
            "ytd_change_pct": -12.0,
            "options_liquidity_proxy": {
                "avg_option_vol_total": 15000, "avg_call_vol": 6000, "avg_put_vol": 9000,
                "verdict": "LIQUID", "note": "test"
            },
            "technical": {
                "rsi_14": 38.0, "ema_stack": "BEARISH", "macd_histogram": "BEARISH",
                "bb_upper": 105.0, "bb_lower": 95.0, "bb_width_pct": 9.5,
                "ttm_squeeze": "FIRING", "rvol_mcp": 1.8, "rvol_note": "CONFIRMED",
                "atr_20": 2.1, "nearest_resistance": 108.0, "nearest_support": 92.0,
                "room_to_resistance_pct": 8.0, "room_to_support_pct": 8.0
            },
            "volatility": {
                "iv_rank_13w": 30.0, "iv_rank_26w": 35.0, "iv_rank_52w": 40.0,
                "ivr_gate": "PASS", "live_atm_iv": 28.0, "live_30d_hv": 42.0,
                "iv_hv_ratio": 67.0, "iv_hv_signal": "DEEP_BUYER_EDGE"
            },
            "strike_zone": {
                "expected_move_28d": 6.5, "atm_strike_approx": 100,
                "target_strike_zone_low": 93, "target_strike_zone_high": 100,
                "entry_delta_target_low": 0.45, "entry_delta_target_high": 0.60
            },
            "portfolio": {
                "existing_position": "long_100_shares", "avg_cost": 95.0,
                "unrealized_pnl": 500.0, "portfolio_note": "DIRECTIONAL_ADD"
            },
            "earnings": {"next_date": "VERIFY — not available from MCP", "status": "UNKNOWN"},
            "mcp_chain_candidate": {"note": "deferred to Stage 2"}
        }
    }
}


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_missing_required_field_is_rejected(client):
    """A payload missing 'finalists' should be a loud 400, not a silent pass-through."""
    bad_payload = {k: v for k, v in FIXTURE_PAYLOAD.items() if k != "finalists"}
    resp = client.post("/analyze/centaur", json=bad_payload)
    assert resp.status_code == 400
    assert "SCHEMA_VIOLATION" in resp.json.get("error", "") or "finalists" in resp.json.get("message", "").lower()


def test_direction_filters_option_type(client):
    """A BEARISH payload should never surface a CALL as the recommended trade."""
    mock_options = [
        {"symbol": "TEST_CALL", "type": "call", "efficiency": 0.99, "strike": 100, "expiration": "2026-08-01",
         "bid": 1, "ask": 1.1, "bid_size": 10, "ask_size": 10, "spread": 0.05, "open_interest": 1000,
         "volume": 500, "delta": 0.5, "theta": -0.02},
        {"symbol": "TEST_PUT", "type": "put", "efficiency": 0.80, "strike": 95, "expiration": "2026-08-01",
         "bid": 1, "ask": 1.1, "bid_size": 10, "ask_size": 10, "spread": 0.05, "open_interest": 1000,
         "volume": 500, "delta": 0.5, "theta": -0.025},
    ]
    payload = dict(FIXTURE_PAYLOAD)
    payload["timestamp"] = datetime.now(timezone.utc).isoformat()
    with patch("app.get_quant_options", return_value=(mock_options, {"total": 2, "oi": 0, "spread": 0, "delta": 0, "gravity": 0})):
        resp = client.post("/analyze/centaur", json=payload)
    assert resp.status_code == 200
    returned_types = {o["type"].lower() for o in resp.json["quant_candidates"]}
    assert "call" not in returned_types, "BEARISH payload should never return a call as a candidate"


def test_high_iv_hv_ratio_triggers_stand_down(client):
    """iv_hv_ratio >= 100.0 (SELLER_EDGE) should stand down, not synthesize a trade."""
    payload = dict(FIXTURE_PAYLOAD)
    payload["finalists"] = dict(payload["finalists"])
    payload["finalists"]["TEST"] = dict(payload["finalists"]["TEST"])
    payload["timestamp"] = datetime.now(timezone.utc).isoformat()
    payload["finalists"]["TEST"]["volatility"] = dict(payload["finalists"]["TEST"]["volatility"])
    payload["finalists"]["TEST"]["volatility"]["iv_hv_ratio"] = 135.0
    payload["finalists"]["TEST"]["volatility"]["iv_hv_signal"] = "SELLER_EDGE"

    resp = client.post("/analyze/centaur", json=payload)
    # Based on our implementation, the engine returns a 400 for EDGE_VIOLATION
    assert resp.status_code == 400
    assert "EDGE_VIOLATION" in resp.json.get("error", "")
