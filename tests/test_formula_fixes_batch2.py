"""Kiểm thử ADR-033: Volume Profile trải theo dải High-Low (F-4) và loại nến ngày chưa đóng (F-5)."""

from datetime import datetime, timedelta, timezone

from src.collector.fialda_scanner import analyze_microstructure_ohlcv
from src.microstructure_engine.volume_profile import compute_volume_profile_from_bars

VN_TZ = timezone(timedelta(hours=7))


def test_volume_profile_spreads_volume_across_bar_range():
    """Một phiên KL rất lớn nhưng biên độ rộng không được biến cả dải giá thành 1 điểm POC duy nhất."""
    highs = [10.0, 10.0, 10.0, 14.0]
    lows = [9.0, 9.0, 9.0, 6.0]
    vols = [100.0, 100.0, 100.0, 400.0]
    vp = compute_volume_profile_from_bars(highs, lows, vols, num_bins=8)
    total = sum(b.volume for b in vp.bins)
    assert abs(total - 700.0) < 1e-6  # bảo toàn tổng KL
    # 3 phiên tập trung 9-10 + phần của phiên rộng -> POC nằm trong vùng 9-10, không phải giá điển hình của phiên rộng
    assert 9.0 <= vp.poc_price <= 10.0
    assert vp.val_price <= vp.poc_price <= vp.vah_price


def test_volume_profile_flat_bars():
    vp = compute_volume_profile_from_bars([5.0, 5.0], [5.0, 5.0], [10.0, 20.0])
    assert vp.poc_price == 5.0


def _ohlcv(n: int, last_day: datetime):
    days = [last_day - timedelta(days=n - 1 - i) for i in range(n)]
    return {
        "t": [int(d.timestamp()) for d in days],
        "o": [10.0] * n,
        "h": [10.5] * (n - 1) + [13.0],
        "l": [9.5] * (n - 1) + [9.0],
        "c": [10.0] * (n - 1) + [12.0],
        "v": [1_000_000.0] * (n - 1) + [50_000.0],   # phiên hôm nay mới khớp một phần KL
    }


def test_unclosed_today_bar_is_excluded_from_atr_and_adtv_in_session():
    today_bar = datetime(2026, 12, 7, 9, 0, tzinfo=VN_TZ)
    data = _ohlcv(21, today_bar)
    morning = datetime(2026, 12, 7, 10, 0, tzinfo=VN_TZ)
    after_close = datetime(2026, 12, 7, 15, 30, tzinfo=VN_TZ)

    in_session = analyze_microstructure_ohlcv("ABC", 12.0, data, now_dt=morning)
    closed = analyze_microstructure_ohlcv("ABC", 12.0, data, now_dt=after_close)

    # Trong phiên: ATR chỉ từ các nến đã đóng (biên độ 1.0), không bị nến dở dang 9.0-13.0 kéo lên
    assert in_session["atr_14"] == 1.0
    assert closed["atr_14"] > 1.0
    # ADTV20 trong phiên không bị phiên dở dang (KL nhỏ) kéo xuống
    assert in_session["adtv20_billion"] > closed["adtv20_billion"]
    # Vị trí giá trong biên độ hôm nay vẫn dùng nến hôm nay: (12 - 9) / (13 - 9) = 0.75
    assert in_session["close_pos_in_range"] == 0.75


def test_without_timestamps_behaviour_is_unchanged():
    data = _ohlcv(21, datetime(2026, 12, 7, 9, 0, tzinfo=VN_TZ))
    data.pop("t")
    res = analyze_microstructure_ohlcv("ABC", 12.0, data, now_dt=datetime(2026, 12, 7, 10, 0, tzinfo=VN_TZ))
    assert res["atr_14"] > 1.0


def test_neutral_flow_is_not_labelled_distribution():
    """F-6: Ngoại trung tính (+0.2 tỷ), tích lũy hạng C, không có Tự doanh -> TRUNG_TINH, không phải NGUY HIỂM XẢ."""
    from src.collector.fialda_scanner import classify_dual_flow

    regime, badge, _ = classify_dual_flow(
        foreign_net_val=0.2, acc_diss="C", signal_type="NONE", rrg_r=99.0, rrg_m=99.0,
        prop_net_actual_billion=None, ibd_composite=60, close_position_in_range=0.4,
    )
    assert regime == "TRUNG_TINH"
    assert "TRUNG TÍNH" in badge

    # Ngoại bán ròng đáng kể + phân phối D vẫn là rủi ro xả
    regime_d, _, _ = classify_dual_flow(
        foreign_net_val=-3.0, acc_diss="D", signal_type="NONE", prop_net_actual_billion=None,
    )
    assert regime_d == "RUI_RO_XA"


def test_retail_sizing_never_exceeds_risk_budget_to_force_a_lot():
    """F-9: NAV 100tr, rủi ro 1.25% = 1.25tr; giá 200k, SL cách 15k -> chỉ đủ 83 cp -> không mở vị thế (trước đây ép 100 cp, rủi ro 1.5tr)."""
    from src.risk_engine.position_sizer import calculate_retail_t25_position_size

    plan = calculate_retail_t25_position_size(
        equity_vnd=100_000_000, current_price_vnd=200.0, stop_loss_price_vnd=185.0, risk_pct=1.25,
    )
    assert plan.target_shares == 0
    assert "Ngân sách rủi ro" in plan.lot_warning

    ok = calculate_retail_t25_position_size(
        equity_vnd=100_000_000, current_price_vnd=50.0, stop_loss_price_vnd=47.0, risk_pct=1.25,
    )
    assert ok.target_shares > 0
    assert ok.max_risk_vnd <= 100_000_000 * 0.0125


def test_price_unit_threshold_is_unified():
    """F-10: giá 600 (nghìn đồng) phải hiểu là 600,000 VND ở cả 2 module."""
    from src.risk_engine.liquidity_sizer import normalize_price_vnd

    assert normalize_price_vnd(600.0) == 600_000.0
    assert normalize_price_vnd(25_000.0) == 25_000.0


def _scan_hpg_with_rating(rating: dict, avg_vol20: float = 1_500_000, scanner_out: list = None):
    from unittest.mock import patch
    from src.collector.fialda_scanner import FialdaScanner

    scanner = FialdaScanner(username="u", password="p")
    scanner.token = "eyJhbGciOiJIUzI1NiJ9.live_test.sig"
    infos = {
        "HPG": {
            "PriceInfo": {"currentPrice": 22.0, "totalVal": 0.0},
            "DailyStatistic": {"avgVol20D": avg_vol20},
            "ForeignTrade": {"totalForeignNetValue": 10e9},
        }
    }
    if scanner_out is not None:
        scanner_out.append(scanner)
    with patch.object(scanner, "get_expert_buy_signals", return_value={"HPG": {"item1": True, "item2": 21.7, "item3": 22.2}}),          patch.object(scanner, "get_expert_value_surge", return_value=[]),          patch.object(scanner, "get_rrg_data", return_value={"HPG": {"r": 102.0, "m": 101.5}}),          patch.object(scanner, "get_market_top_symbols", return_value=[]),          patch.object(scanner, "get_stock_infos", return_value=infos),          patch.object(scanner, "get_recent_ohlcv_batch", return_value={}),          patch.object(scanner, "get_market_breadth", return_value={"advances": 200, "declines": 100, "noChange": 50}),          patch.object(scanner, "get_live_basis_points", return_value=1.0),          patch.object(scanner, "get_expert_rating", return_value=rating):
        return scanner.scan_top_rockets(top_n=5, record_history=False)


def test_missing_ratings_add_no_ranking_points():
    """F-7: mã thiếu rating Fialda không được cộng điểm RS/IBD/Acc-Diss mặc định (trước đây ~17.5 điểm 'miễn phí')."""
    rated = _scan_hpg_with_rating({"rS1M": 50, "compositeRating": 50, "accDissRating": "C"})
    missing = _scan_hpg_with_rating({})
    assert len(rated) == 1 and len(missing) == 1
    # Cùng giá trị trung lập 50/50/C, nhưng bản thiếu dữ liệu mất đúng 50*0.20 + 50*0.15 = 17.5 điểm
    assert round(rated[0].ranking_score - missing[0].ranking_score, 1) == 17.5
    assert "Thiếu rating Fialda" in missing[0].catalyst
    assert "IBD=N/A" in missing[0].catalyst


def test_pe_t0_is_derived_from_price_and_eps_when_api_omits_it():
    """API không trả P/E: tự tính = thị giá (đồng) / EPS TTM (đồng). HPG 22.0 nghìn, EPS 2,200đ -> P/E 10."""
    from unittest.mock import patch
    from src.collector.fialda_scanner import FialdaScanner

    scanner = FialdaScanner(username="u", password="p")
    scanner.token = "eyJhbGciOiJIUzI1NiJ9.live_test.sig"
    infos = {
        "HPG": {
            "PriceInfo": {"currentPrice": 22.0, "totalVal": 0.0},
            "BasicInfo": {"eps_TTM": 2200.0},
            "DailyStatistic": {"avgVol20D": 1_500_000},
            "ForeignTrade": {"totalForeignNetValue": 10e9},
        }
    }
    with patch.object(scanner, "get_expert_buy_signals", return_value={"HPG": {"item1": True, "item2": 21.7, "item3": 22.2}}), \
         patch.object(scanner, "get_expert_value_surge", return_value=[]), \
         patch.object(scanner, "get_rrg_data", return_value={"HPG": {"r": 102.0, "m": 101.5}}), \
         patch.object(scanner, "get_market_top_symbols", return_value=[]), \
         patch.object(scanner, "get_stock_infos", return_value=infos), \
         patch.object(scanner, "get_recent_ohlcv_batch", return_value={}), \
         patch.object(scanner, "get_market_breadth", return_value={"advances": 200, "declines": 100, "noChange": 50}), \
         patch.object(scanner, "get_live_basis_points", return_value=1.0), \
         patch.object(scanner, "get_expert_rating", return_value={"rS1M": 85, "compositeRating": 86, "accDissRating": "A"}):
        res = scanner.scan_top_rockets(top_n=5, record_history=False)
    assert len(res) == 1
    assert res[0].pe_t0 == 10.0


def test_scan_window_blocks_weekends_holidays_and_night():
    from src.collector.fialda_scanner import scan_window_status

    assert scan_window_status(datetime(2026, 12, 7, 10, 18, tzinfo=VN_TZ))[0] is True    # Thứ Hai phiên sáng
    assert scan_window_status(datetime(2026, 12, 7, 19, 8, tzinfo=VN_TZ))[0] is True     # chốt sổ EOD
    assert scan_window_status(datetime(2026, 12, 5, 3, 40, tzinfo=VN_TZ))[0] is False     # Thứ Bảy 03:40 (đã xảy ra)
    assert scan_window_status(datetime(2026, 12, 8, 1, 0, tzinfo=VN_TZ))[0] is False      # nửa đêm ngày thường
    assert scan_window_status(datetime(2026, 9, 2, 10, 0, tzinfo=VN_TZ))[0] is False      # Quốc khánh


def test_scan_reports_reject_reasons_when_top_0(capsys):
    """TOP 0 phải để lại dấu vết vì sao các mã bị loại."""
    holder: list = []
    # ADTV20 = 10,000 cp * 22,000đ = 0.22 tỷ < 10 tỷ (ngưỡng MUA ADR-035) -> bị loại vì thanh khoản -> TOP 0
    res = _scan_hpg_with_rating(
        {"rS1M": 85, "compositeRating": 86, "accDissRating": "A"}, avg_vol20=10_000, scanner_out=holder,
    )
    assert res == []
    assert holder[0].last_reject_reasons == {"thanh_khoan_duoi_10ty": 1}
    assert holder[0].last_reject_details == {"HPG": "thanh_khoan_duoi_10ty"}
    assert "thanh_khoan_duoi_10ty=1" in capsys.readouterr().out
