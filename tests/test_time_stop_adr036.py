"""Kiểm thử ADR-036: time-stop theo xu hướng VN-Index (giải quyết F-11 của rà soát 07/12/2026).

Luật: VN-Index trên MA50 -> chỉ tất toán sau 7 phiên nếu lệnh đang LỖ (lãi < 0%);
VN-Index dưới MA50 hoặc không có dữ liệu -> giữ nguyên luật ADR-024 (7 phiên & lãi < 3%).
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.backtesting.gate_replay import (
    DailySeries,
    ReplayObservation,
    evaluate_policy,
    market_uptrend_series,
    resimulate_exits,
    simulate_t25_exit,
)
from src.collector.entry_gates import ADAPTIVE_ADR035_POLICY, GateInput
from src.collector.fialda_scanner import FialdaCandidate, FialdaScanner, enrich_candidates_with_trailing_stop_and_history
from src.risk_engine.signal_tracker import SignalTracker
from src.risk_engine.time_stop import (
    ADR024_RULE,
    LEGACY_ADR024_POLICY,
    REGIME_ADR036_POLICY,
    TIME_STOP_POLICY_ENV,
    TimeStopPolicy,
    TimeStopRule,
    get_active_time_stop_policy,
    is_market_uptrend,
    regime_label,
)

VN_TZ = timezone(timedelta(hours=7))
T0 = datetime(2026, 10, 19, 10, 0, tzinfo=VN_TZ)   # Thứ Hai
T7 = datetime(2026, 10, 28, 14, 0, tzinfo=VN_TZ)   # 7 phiên giao dịch thực sau T0


# ---------------------------------------------------------------- 1. Luật & chính sách
def test_rule_boundaries():
    r = TimeStopRule(min_sessions=7, min_gain_pct=0.0)
    assert r.triggered(7, -0.01) is True
    assert r.triggered(7, 0.0) is False          # đúng hòa vốn chưa phải lỗ
    assert r.triggered(6, -5.0) is False         # chưa đủ phiên
    assert ADR024_RULE.triggered(7, 2.99) is True
    assert ADR024_RULE.triggered(7, 3.0) is False


def test_rule_cannot_fire_before_t25_settlement():
    with pytest.raises(ValueError):
        TimeStopRule(min_sessions=1, min_gain_pct=3.0)


def test_policy_resolves_rule_by_regime_and_is_fail_safe():
    p = REGIME_ADR036_POLICY
    assert p.rule_for(True) == TimeStopRule(7, 0.0)
    assert p.rule_for(False) == ADR024_RULE
    assert p.rule_for(None) == ADR024_RULE       # không có dữ liệu thị trường -> luật thận trọng cũ
    assert LEGACY_ADR024_POLICY.rule_for(True) == ADR024_RULE


def test_policy_env_switch(monkeypatch):
    assert get_active_time_stop_policy("") is REGIME_ADR036_POLICY
    for v in ("legacy", "ADR024", "adr-024"):
        assert get_active_time_stop_policy(v) is LEGACY_ADR024_POLICY
    monkeypatch.setenv(TIME_STOP_POLICY_ENV, "legacy")
    assert get_active_time_stop_policy() is LEGACY_ADR024_POLICY
    assert SignalTracker().time_stop_policy is LEGACY_ADR024_POLICY


def test_market_uptrend_from_closes():
    rising = [1000.0 + i for i in range(60)]
    falling = [1100.0 - i for i in range(60)]
    assert is_market_uptrend(rising, 50) is True
    assert is_market_uptrend(falling, 50) is False
    assert is_market_uptrend(rising[:49], 50) is None    # chưa đủ 50 phiên
    assert is_market_uptrend([], 50) is None
    assert is_market_uptrend([None, 0.0] + rising, 50) is True   # bỏ giá trị rỗng / 0
    assert regime_label(True) == "VN-Index trên MA50"
    assert regime_label(None) == "chưa rõ xu hướng VN-Index"


def test_uptrend_series_is_point_in_time():
    closes = [1000.0 + i for i in range(60)] + [900.0] * 5
    s = market_uptrend_series(closes, 50)
    assert s[48] is None and s[49] is True and s[59] is True
    assert s[60] is False                               # cú sập phiên 60 chỉ ảnh hưởng từ phiên 60
    assert market_uptrend_series(closes[:60], 50) == s[:60]   # không nhìn trước


# ---------------------------------------------------------------- 2. Sổ cái live
def _stale(st: SignalTracker, pnl_pct: float):
    entry = 27.30
    return st.evaluate_status_and_advice(
        entry_orig=entry, cur_price=round(entry * (1 + pnl_pct / 100.0), 4), cur_stop=26.00, tp1=29.40, tp2=30.70,
        holding_days=9, trading_days=7, low_price=26.80, min_price_reached=26.80,
    )


def test_ledger_uptrend_keeps_flat_winner_and_cuts_loser(tmp_path: Path):
    st = SignalTracker(signals_file=tmp_path / "s.jsonl")
    st.time_stop_policy = REGIME_ADR036_POLICY
    st.market_uptrend = True
    status, _, advice, _ = _stale(st, +1.5)
    assert status == "ACTIVE"
    assert "TẤT TOÁN" not in advice
    status, perm, advice, _ = _stale(st, -0.5)
    assert status == "TIME_OUT" and perm == "STALE_SIGNAL"
    assert "VN-Index trên MA50" in advice and "7 phiên & lãi < +0%" in advice


@pytest.mark.parametrize("uptrend", [False, None])
def test_ledger_downtrend_or_unknown_keeps_adr024(tmp_path: Path, uptrend):
    st = SignalTracker(signals_file=tmp_path / "s.jsonl")
    st.time_stop_policy = REGIME_ADR036_POLICY
    st.market_uptrend = uptrend
    status, _, advice, _ = _stale(st, +1.5)
    assert status == "TIME_OUT"
    assert "7 phiên & lãi < +3%" in advice
    status, _, _, _ = _stale(st, +3.2)
    assert status == "ACTIVE"


def test_ledger_legacy_rollback_ignores_regime(tmp_path: Path):
    st = SignalTracker(signals_file=tmp_path / "s.jsonl")
    st.time_stop_policy = LEGACY_ADR024_POLICY
    st.market_uptrend = True
    status, _, _, _ = _stale(st, +1.5)
    assert status == "TIME_OUT"


def _cand(symbol: str, price: float, stop: float, tp1: float, tp2: float) -> FialdaCandidate:
    return FialdaCandidate(
        symbol=symbol, price=price, signal_type="CHO_MUA_CHAN_SONG",
        entry_low=round(price * 0.985, 2), entry_high=round(price * 1.015, 2),
        stop_loss=stop, target_1m=tp2, rs_1m=85, composite_rating=85, acc_diss_rating="A",
        rrg_r=102.0, rrg_m=101.0, foreign_net_value_billion=5.0, ranking_score=85.0,
        catalyst="ADR-036", tp1=tp1, tp2=tp2,
    )


@pytest.mark.parametrize("uptrend,expected", [(True, "ACTIVE"), (False, "TIME_OUT"), (None, "TIME_OUT")])
def test_update_signals_applies_regime_on_real_ledger_flow(tmp_path: Path, uptrend, expected):
    """Luồng ghi sổ cái thật: 7 phiên, lãi +1% -> giữ khi thị trường khỏe, tất toán khi yếu / không rõ."""
    st = SignalTracker(
        signals_file=tmp_path / "signals.jsonl", scorecard_file=tmp_path / "sc.md", ml_dataset_file=tmp_path / "ml.csv",
    )
    st.time_stop_policy = REGIME_ADR036_POLICY
    st.update_signals([_cand("GMD", 50.00, 47.75, 53.58, 56.00)], current_time=T0)
    st.market_uptrend = uptrend
    sigs = st.update_signals([], current_time=T7, live_prices={"GMD": 50.50})
    assert sigs["GMD"].trading_days == 7
    assert sigs["GMD"].status == expected
    assert sigs["GMD"].is_closed is (expected == "TIME_OUT")
    if expected == "TIME_OUT":
        assert sigs["GMD"].outcome_label == "TIME_OUT" and sigs["GMD"].target_win_binary == 0


def test_enrich_passes_regime_to_tracker(tmp_path: Path):
    st = SignalTracker(
        signals_file=tmp_path / "signals.jsonl", scorecard_file=tmp_path / "sc.md", ml_dataset_file=tmp_path / "ml.csv",
    )
    enrich_candidates_with_trailing_stop_and_history(
        [_cand("HPG", 25.0, 23.9, 26.9, 28.1)], record_history=False, signal_tracker=st, market_uptrend=True,
    )
    assert st.market_uptrend is True


def test_scanner_regime_is_none_without_real_token():
    """Token test / không token -> không gọi mạng, trả None (luật thận trọng ADR-024)."""
    sc = FialdaScanner(username="u", password="p")
    sc.token = "fake_token"
    assert sc.get_market_uptrend() is None
    sc.token = None
    assert sc.get_market_uptrend() is None


# ---------------------------------------------------------------- 3. Replay (cùng luật với live)
def _flat_series(n: int, close: float = 20.2) -> DailySeries:
    rows = [(20.0, 20.0, 20.0, 20.0)] + [(close, close + 0.1, close - 0.1, close)] * n
    return DailySeries(
        t=[None] * len(rows), o=[r[0] for r in rows], h=[r[1] for r in rows],
        l=[r[2] for r in rows], c=[r[3] for r in rows], v=[1e6] * len(rows),
    )


def test_replay_exit_follows_regime():
    s = _flat_series(25, close=20.2)    # +1% đi ngang, không chạm SL 19 / TP1 21.5
    legacy = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=LEGACY_ADR024_POLICY)
    assert legacy.outcome == "TIME_OUT" and legacy.sessions_held == 7
    up = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=REGIME_ADR036_POLICY, market_uptrend=[True] * 26)
    assert up.outcome == "TIME_OUT" and up.sessions_held == 20       # chỉ hết hạn tối đa 20 phiên
    down = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=REGIME_ADR036_POLICY, market_uptrend=[False] * 26)
    assert down.sessions_held == 7
    unknown = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=REGIME_ADR036_POLICY)
    assert unknown.sessions_held == 7
    losing = simulate_t25_exit(_flat_series(25, 19.8), 0, 20.0, 19.0, 21.5, 22.5,
                               time_stop=REGIME_ADR036_POLICY, market_uptrend=[True] * 26)
    assert losing.outcome == "TIME_OUT" and losing.sessions_held == 7


def test_replay_regime_switch_mid_trade_uses_session_regime():
    s = _flat_series(25, close=20.2)
    regime = [True] * 10 + [False] * 16     # thị trường gãy MA50 từ phiên 10
    r = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=REGIME_ADR036_POLICY, market_uptrend=regime)
    assert r.sessions_held == 10


def test_resimulate_exits_and_policy_metrics_report_nav_and_holding():
    s = _flat_series(25, close=20.2)
    bars = {"AAA": s}
    gi = GateInput(price=20.0, adtv20_billion=50.0, atr_14=0.5, poc_price=20.0, val_price=19.6,
                   atr_dist_from_poc=0.0, close_pos_in_range=0.7)
    base = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5, time_stop=LEGACY_ADR024_POLICY)
    ob = ReplayObservation(day="2025-03-03", symbol="AAA", gate_input=gi, proxy_score=10.0, exit=base,
                           fwd_returns={3: 0.01, 5: 0.01, 10: 0.01}, entry_index=0, stop_loss=19.0, tp1=21.5, tp2=22.5)
    vni = [1000.0 + i for i in range(26)]   # < 50 phiên -> xu hướng None -> luật ADR-024
    same = resimulate_exits([ob], bars, vni, REGIME_ADR036_POLICY)
    assert same[0].exit.sessions_held == 7
    short_ma = TimeStopPolicy("ADR-036/MA5", TimeStopRule(7, 0.0), ADR024_RULE, regime_ma_sessions=5)
    up = resimulate_exits([ob], bars, vni, short_ma)   # VN-Index tăng đều, trên MA5 từ phiên thứ 5
    assert up[0].exit.sessions_held == 20 and up[0].stop_loss == 19.0
    m = evaluate_policy(up, ADAPTIVE_ADR035_POLICY, ("2025-01-01", "2026-01-01"), mc_orders=2)
    assert m.trades == 1 and m.avg_sessions_held == 20
    assert m.nav_return_pct == pytest.approx(0.2 * (20.2 / 20.0 - 1 - 0.004) * 100.0)
