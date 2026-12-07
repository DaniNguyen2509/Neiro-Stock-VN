"""Kiểm thử ADR-032: Cổng T+2.5 cho cắt lỗ/chốt lời, nhãn thắng theo TP1 và cập nhật sổ cái khi quét ra TOP 0."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from src.collector import fialda_scanner as fs_module
from src.collector.fialda_scanner import FialdaCandidate, FialdaScanner
from src.risk_engine.signal_tracker import ActiveSignal, SignalTracker, is_t25_settled

VN_TZ = timezone(timedelta(hours=7))

# Lịch tham chiếu: Thứ Hai 19/10/2026 là T0
T0 = datetime(2026, 10, 19, 10, 0, tzinfo=VN_TZ)
T1_PM = datetime(2026, 10, 20, 14, 0, tzinfo=VN_TZ)
T2_AM = datetime(2026, 10, 21, 10, 30, tzinfo=VN_TZ)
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
        catalyst="ADR-032", tp1=tp1, tp2=tp2,
    )


def test_is_t25_settled_boundaries():
    """Hàng chỉ về từ 13:00 phiên T+2; T0, T+1 và sáng T+2 vẫn đóng băng."""
    assert is_t25_settled(0, T0) is False
    assert is_t25_settled(1, T1_PM) is False
    assert is_t25_settled(2, T2_AM) is False
    assert is_t25_settled(2, datetime(2026, 10, 21, 12, 59, tzinfo=VN_TZ)) is False
    assert is_t25_settled(2, datetime(2026, 10, 21, 13, 0, tzinfo=VN_TZ)) is True
    assert is_t25_settled(3, T3_AM) is True


def test_frozen_stop_breach_then_recovery_is_not_stopped_out(tmp_path: Path):
    """Như ca HII/PNJ: thủng SL ở T+1 (chưa bán được) rồi hồi lên trên SL trước khi hàng về -> KHÔNG đóng lệnh."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("HII", 10.00, 9.50, 10.80, 11.30)], current_time=T0)

    sigs = st.update_signals([], current_time=T1_PM, live_prices={"HII": 9.20}, live_lows={"HII": 9.10})
    assert sigs["HII"].is_closed is False
    assert sigs["HII"].status == "ACTIVE"
    assert sigs["HII"].buy_permission == "EXTENDED_NO_CHASING"
    assert "VÙNG ĐÓNG BĂNG T+2.5" in sigs["HII"].advice_note
    assert sigs["HII"].mae_pct == -9.0  # MAE vẫn ghi nhận đáy thật cho ML

    sigs = st.update_signals([], current_time=T2_PM, live_prices={"HII": 9.80}, live_lows={"HII": 9.10})
    # Đáy ngày T+2 (9.10) hình thành buổi sáng khi hàng chưa về -> chỉ xét thị giá 9.80 > SL 9.50
    assert sigs["HII"].is_closed is False
    assert sigs["HII"].status == "ACTIVE"
    assert sigs["HII"].min_price_since_settled == 9.80


def test_frozen_stop_breach_still_below_at_t2_afternoon_is_stopped_out(tmp_path: Path):
    """Thủng SL khi chưa có hàng và vẫn dưới SL lúc hàng về chiều T+2 -> STOPPED_OUT."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("PNJ", 80.0, 76.0, 86.0, 90.0)], current_time=T0)
    st.update_signals([], current_time=T1_PM, live_prices={"PNJ": 74.0})

    sigs = st.update_signals([], current_time=T2_PM, live_prices={"PNJ": 75.5})
    assert sigs["PNJ"].status == "STOPPED_OUT"
    assert sigs["PNJ"].outcome_label == "STOP_LOSS"
    assert sigs["PNJ"].is_closed is True
    assert sigs["PNJ"].target_win_binary == 0


def test_intraday_low_after_settlement_still_triggers_stop(tmp_path: Path):
    """Sau khi hàng về, đáy trong phiên (True Low, ADR-024) vẫn kích hoạt cắt lỗ dù giá đóng hồi lên."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("VCI", 19.15, 18.58, 20.00, 20.57)], current_time=T0)
    st.update_signals([], current_time=T2_PM, live_prices={"VCI": 19.30})

    sigs = st.update_signals([], current_time=T3_AM, live_prices={"VCI": 19.40}, live_lows={"VCI": 18.40})
    assert sigs["VCI"].status == "STOPPED_OUT"
    assert sigs["VCI"].min_price_since_settled == 18.40


def test_tp2_touched_while_frozen_does_not_close_position(tmp_path: Path):
    """Chạm TP2 ở T+1 khi chưa có hàng -> chưa thể chốt: giữ mở, dời SL hòa vốn; hàng về vẫn trên TP2 -> WIN_TP2."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("DXS", 10.00, 9.50, 10.80, 11.30)], current_time=T0)

    sigs = st.update_signals([], current_time=T1_PM, live_prices={"DXS": 11.40})
    assert sigs["DXS"].is_closed is False
    assert sigs["DXS"].status == "TP1_REACHED"
    assert sigs["DXS"].current_stop_loss == 10.00
    assert sigs["DXS"].target_win_binary == 1

    sigs = st.update_signals([], current_time=T2_PM, live_prices={"DXS": 11.35})
    assert sigs["DXS"].status == "TP2_REACHED"
    assert sigs["DXS"].outcome_label == "WIN_TP2"
    assert sigs["DXS"].is_closed is True


def test_time_out_with_mfe_above_5pct_but_below_tp1_is_not_a_win(tmp_path: Path):
    """F-2: MFE +6% nhưng TP1 = +7.15% chưa bao giờ chạm -> hết hạn là TIME_OUT, nhãn thắng = 0."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("GMD", 50.00, 47.75, 53.58, 56.00)], current_time=T0)

    sigs = st.update_signals([], current_time=T3_AM, live_prices={"GMD": 53.00})  # +6.0%
    assert sigs["GMD"].mfe_pct == 6.0
    assert sigs["GMD"].target_win_binary == 0

    t8 = datetime(2026, 10, 28, 14, 0, tzinfo=VN_TZ)  # 7 phiên thực sau T0
    sigs = st.update_signals([], current_time=t8, live_prices={"GMD": 50.50})
    assert sigs["GMD"].status == "TIME_OUT"
    assert sigs["GMD"].outcome_label == "TIME_OUT"
    assert sigs["GMD"].target_win_binary == 0


def test_time_out_after_touching_tp1_keeps_win_tp1_label(tmp_path: Path):
    """Đã chạm TP1 rồi hết hạn -> WIN_TP1, nhãn thắng = 1."""
    st = _tracker(tmp_path)
    st.update_signals([_cand("FPT", 50.00, 47.75, 53.58, 56.00)], current_time=T0)
    st.update_signals([], current_time=T3_AM, live_prices={"FPT": 53.80})

    t8 = datetime(2026, 10, 28, 14, 0, tzinfo=VN_TZ)
    sigs = st.update_signals([], current_time=t8, live_prices={"FPT": 51.00})
    assert sigs["FPT"].status == "TIME_OUT"
    assert sigs["FPT"].outcome_label == "WIN_TP1"
    assert sigs["FPT"].target_win_binary == 1


def test_scan_returning_top_0_still_updates_open_positions(tmp_path: Path):
    """F-1: Phiên quét không có mã nào đạt chuẩn (TOP 0) vẫn phải cập nhật giá & xét SL cho vị thế đang mở."""
    ledger = tmp_path / "active.jsonl"
    st_seed = SignalTracker(signals_file=ledger, scorecard_file=tmp_path / "sc.md", ml_dataset_file=tmp_path / "ml.csv")
    st_seed.save_active_signals({
        "NAB": ActiveSignal(
            symbol="NAB", first_signal_date="2026-10-19 10:00:00", last_updated="2026-10-19 10:00:00",
            entry_original=12.60, current_price=12.60, pnl_pct=0.0, holding_days=0,
            initial_stop_loss=12.03, current_stop_loss=12.03, tp1=13.51, tp2=14.08,
            status="ACTIVE", buy_permission="BUY_OK", advice_note="",
        )
    })

    scanner = FialdaScanner(username="u", password="p")
    scanner.token = "scan_token"  # token không thuộc danh sách dummy để bật nhánh lấy giá công khai
    scan_time = datetime(2026, 10, 23, 10, 30, tzinfo=VN_TZ)  # T+4: hàng đã về

    def _tracker_factory(*args, **kwargs):
        return SignalTracker(signals_file=ledger, scorecard_file=tmp_path / "sc.md", ml_dataset_file=tmp_path / "ml.csv")

    with patch.object(fs_module, "SignalTracker", side_effect=_tracker_factory), \
\
            patch.object(scanner, "get_expert_buy_signals", return_value={}), \
            patch.object(scanner, "get_expert_value_surge", return_value=[]), \
            patch.object(scanner, "get_rrg_data", return_value={}), \
            patch.object(scanner, "get_market_top_symbols", return_value=[]), \
            patch.object(scanner, "get_stock_infos", return_value={}), \
            patch.object(scanner, "get_recent_ohlcv_batch", return_value={}), \
            patch.object(scanner, "get_market_breadth", return_value={"advances": 200, "declines": 150}), \
            patch.object(scanner, "get_live_basis_points", return_value=1.0), \
            patch.object(scanner, "get_prop_trading_map", return_value={}), \
            patch.object(scanner, "get_expert_az_ratings", return_value={}), \
            patch.object(scanner, "get_public_realtime_prices", return_value={"NAB": 11.80}), \
            patch.object(fs_module.RankingHistoryTracker, "record_snapshot") as mock_snapshot:
        top = scanner.scan_top_rockets(top_n=20, record_history=True, scan_time=scan_time)

    assert top == []
    mock_snapshot.assert_not_called()  # TOP 0 thì không ghi snapshot xếp hạng rỗng
    nab = SignalTracker(signals_file=ledger).load_active_signals()["NAB"]
    assert nab.current_price == 11.80
    assert nab.status == "STOPPED_OUT"
    assert nab.last_updated == "2026-10-23 10:30:00"
