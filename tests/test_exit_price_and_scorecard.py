"""Kiểm thử ADR-033: giá thoát lệnh thực tế khi đóng vị thế, scorecard tách lệnh đã đóng và đếm theo phiên."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.collector.fialda_scanner import FialdaCandidate
from src.risk_engine.signal_tracker import SignalTracker, format_public_anti_fomo_badge

VN_TZ = timezone(timedelta(hours=7))
T0 = datetime(2026, 10, 19, 10, 0, tzinfo=VN_TZ)       # Thứ Hai
T2_PM = datetime(2026, 10, 21, 13, 30, tzinfo=VN_TZ)
T3_AM = datetime(2026, 10, 22, 10, 0, tzinfo=VN_TZ)


def _tracker(tmp_path: Path) -> SignalTracker:
    return SignalTracker(
        signals_file=tmp_path / "signals.jsonl",
        scorecard_file=tmp_path / "scorecard.md",
        ml_dataset_file=tmp_path / "ml.csv",
    )


def _cand(symbol: str, price: float, stop: float, tp1: float, tp2: float) -> FialdaCandidate:
    return FialdaCandidate(
        symbol=symbol, price=price, signal_type="CHO_MUA_CHAN_SONG",
        entry_low=round(price * 0.985, 2), entry_high=round(price * 1.015, 2),
        stop_loss=stop, target_1m=tp2, rs_1m=85, composite_rating=85, acc_diss_rating="A",
        rrg_r=102.0, rrg_m=101.0, foreign_net_value_billion=5.0, ranking_score=85.0,
        catalyst="ADR-033", tp1=tp1, tp2=tp2,
    )


def test_intraday_stop_exits_at_stop_level_not_at_recovered_price(tmp_path: Path):
    """Đáy trong phiên thủng SL nhưng giá đóng hồi lên: lệnh khớp tại SL, lãi/lỗ thực hiện âm (không phải +1.3%)."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("VCI", 19.15, 18.58, 20.00, 20.57)], current_time=T0)
    st.update_signals([], current_time=T2_PM, live_prices={"VCI": 19.30})

    sigs = st.update_signals([], current_time=T3_AM, live_prices={"VCI": 19.40}, live_lows={"VCI": 18.40})
    vci = sigs["VCI"]
    assert vci.status == "STOPPED_OUT"
    assert vci.exit_price == 18.58
    assert vci.realized_pnl_pct == round((18.58 - 19.15) / 19.15 * 100, 2)
    assert vci.pnl_pct == vci.realized_pnl_pct
    assert vci.current_price == 19.40  # thị giá vẫn được ghi nhận riêng


def test_gap_below_stop_exits_at_market_price(tmp_path: Path):
    """Hàng về chiều T+2 khi giá đã dưới SL: bán tại thị giá (thấp hơn SL)."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("PNJ", 80.0, 76.0, 86.0, 90.0)], current_time=T0)
    sigs = st.update_signals([], current_time=T2_PM, live_prices={"PNJ": 74.0})
    assert sigs["PNJ"].status == "STOPPED_OUT"
    assert sigs["PNJ"].exit_price == 74.0
    assert sigs["PNJ"].realized_pnl_pct == -7.5


def test_tp2_exit_price_is_tp2_level(tmp_path: Path):
    st = _tracker(tmp_path)
    st.update_signals([_cand("DXS", 10.00, 9.50, 10.80, 11.30)], current_time=T0)
    sigs = st.update_signals([], current_time=T3_AM, live_prices={"DXS": 11.60})
    assert sigs["DXS"].status == "TP2_REACHED"
    assert sigs["DXS"].exit_price == 11.30
    assert sigs["DXS"].realized_pnl_pct == 13.0


def test_open_position_has_no_exit_price(tmp_path: Path):
    st = _tracker(tmp_path)
    st.update_signals([_cand("FPT", 50.00, 47.75, 53.58, 56.00)], current_time=T0)
    sigs = st.update_signals([], current_time=T3_AM, live_prices={"FPT": 51.00})
    assert sigs["FPT"].is_closed is False
    assert sigs["FPT"].exit_price == 0.0
    assert sigs["FPT"].pnl_pct == 2.0


def test_scorecard_separates_closed_signals(tmp_path: Path):
    st = _tracker(tmp_path)
    st.update_signals(
        [_cand("VCI", 19.15, 18.58, 20.00, 20.57), _cand("FPT", 50.00, 47.75, 53.58, 56.00)],
        current_time=T0,
    )
    st.update_signals([], current_time=T3_AM, live_prices={"VCI": 18.00, "FPT": 51.00})
    md = (tmp_path / "scorecard.md").read_text(encoding="utf-8")
    open_part, closed_part = md.split("### Lệnh vừa đóng")
    assert "**FPT**" in open_part and "**VCI**" not in open_part
    assert "**VCI**" in closed_part and "18.00" in closed_part


def test_stale_badge_counts_trading_sessions_not_calendar_days():
    """Nhãn quá hạn phải hiển thị số phiên giao dịch (T+3), không phải số ngày lịch tính cả cuối tuần."""
    badge = format_public_anti_fomo_badge("EXTENDED_NO_CHASING", 1.0, 3)
    assert "T+3" in badge
    assert format_public_anti_fomo_badge("STALE_SIGNAL", 0.0, 9, status="TIME_OUT").startswith("⏱️")
