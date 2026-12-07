"""Kiểm thử F-8 (ADR-037): trượt giá hiển thị phải là của LỆNH NHỎ LẺ (NAV 100tr) chứ không phải lệnh quỹ 10% ADV20.

Fixture dựng tay để kiểm tra đúng công thức / bước giá. Độ chính xác so với sổ lệnh thật được đo trong
nghiên cứu của ADR-037 (104 mã, sổ lệnh VPS), không kết luận từ file này.
"""

from unittest.mock import patch

import pytest

from src.collector.fialda_scanner import (
    FialdaCandidate,
    FialdaScanner,
    enrich_candidates_with_trailing_stop_and_history,
    format_top_5_markdown,
    format_top_5_report,
)
from src.risk_engine.liquidity_sizer import (
    RETAIL_REFERENCE_NAV_VND,
    calculate_portfolio_capacity,
    estimate_retail_slippage_pct,
    vn_tick_size_vnd,
)
from src.risk_engine.position_sizer import calculate_retail_t25_position_size


# ---------------------------------------------------------------- 1. Bước giá theo sàn
@pytest.mark.parametrize("price,exchange,tick", [
    (9.99, "HOSE", 10.0), (10.0, "HOSE", 50.0), (49.95, "HOSE", 50.0), (50.0, "HOSE", 100.0),
    (9990.0, "HOSE", 10.0), (50000.0, "HOSE", 100.0),  # giá đã ở đơn vị đồng
    (8.0, "HNX", 100.0), (60.0, "hnx", 100.0), (12.0, "UPCOM", 100.0), (12.0, "STX", 100.0),
    (12.0, "", 50.0), (12.0, None, 50.0),  # thiếu sàn -> mặc định HOSE
])
def test_vn_tick_size_bands(price, exchange, tick):
    assert vn_tick_size_vnd(price, exchange) == tick


# ---------------------------------------------------------------- 2. Công thức nửa bước giá + impact
def test_half_tick_only_when_no_adv_or_no_order():
    # 25.000đ HOSE: bước 50đ -> nửa bước = 25/25000 = 0.1%
    assert estimate_retail_slippage_pct(0, 1_000_000, 25.0) == pytest.approx(0.1)
    assert estimate_retail_slippage_pct(700, 0, 25.0) == pytest.approx(0.1)


def test_formula_matches_half_tick_plus_power_law_impact():
    got = estimate_retail_slippage_pct(800, 2_000_000, 25.0, "HOSE", k=2.5, alpha=0.6)
    expect = 0.1 + 2.5 * (800 / 2_000_000) ** 0.6
    assert got == pytest.approx(round(expect, 3))


def test_hnx_costs_more_than_hose_at_same_price():
    assert estimate_retail_slippage_pct(800, 2_000_000, 25.0, "HNX") > estimate_retail_slippage_pct(800, 2_000_000, 25.0, "HOSE")


def test_invalid_price_returns_zero():
    assert estimate_retail_slippage_pct(100, 1_000, 0.0) == 0.0


# ---------------------------------------------------------------- 3. Lệnh nhỏ lẻ khác hẳn lệnh quỹ
def test_retail_slippage_far_below_fund_capacity_slippage():
    price, adtv = 25.0, 50.0
    cap = calculate_portfolio_capacity("HPG", price, adtv, max_participation_pct=0.10)
    plan = calculate_retail_t25_position_size(RETAIL_REFERENCE_NAV_VND, price, price * 0.94, 0.0, symbol="HPG")
    retail = estimate_retail_slippage_pct(plan.target_shares, cap.adv20_shares, price)
    assert cap.estimated_slippage_pct == pytest.approx(0.88, abs=0.01)  # lệnh quỹ 10% ADV20 (giữ nguyên cho quỹ)
    assert retail < 0.15
    assert plan.target_shares * price * 1000 <= 0.20 * RETAIL_REFERENCE_NAV_VND + 1


def test_old_constant_problem_is_gone():
    """Lỗi F-8: luật cũ cho ~0.88% với MỌI mã. Ước tính mới phải thay đổi theo giá/thanh khoản."""
    specs = [(6.5, 15.0), (12.0, 30.0), (25.0, 50.0), (48.0, 120.0), (72.0, 300.0), (130.0, 80.0)]
    old = {calculate_portfolio_capacity("X", p, a).estimated_slippage_pct for p, a in specs}
    new = set()
    for p, a in specs:
        adv = int(a * 1e9 / (p * 1000))
        sh = max(calculate_retail_t25_position_size(RETAIL_REFERENCE_NAV_VND, p, p * 0.94, 0.0).target_shares, 100)
        new.add(estimate_retail_slippage_pct(sh, adv, p))
    assert len(old) == 1
    assert len(new) >= 5


# ---------------------------------------------------------------- 4. Scanner gán trượt giá lệnh nhỏ lẻ
def _cand(symbol="HPG", price=25.0, adtv=50.0, exchange="HOSE") -> FialdaCandidate:
    cap = calculate_portfolio_capacity(symbol, price, adtv, max_participation_pct=0.10)
    return FialdaCandidate(
        symbol=symbol, price=price, signal_type="CHO_MUA", entry_low=price * 0.99, entry_high=price * 1.01,
        stop_loss=round(price * 0.99 * 0.945, 2), target_1m=price * 1.25, rs_1m=80, composite_rating=85,
        acc_diss_rating="B", rrg_r=101.0, rrg_m=101.0, foreign_net_value_billion=1.0, ranking_score=50.0,
        catalyst="test", adtv20_billion=cap.adtv20_billion, adv20_shares=cap.adv20_shares,
        max_shares_capacity=cap.max_shares_recommended, liquidity_score=cap.liquidity_score,
        slippage_est_pct=cap.estimated_slippage_pct, is_liquid=True, exchange=exchange,
    )


def test_enrich_replaces_fund_slippage_with_retail_slippage():
    hose, hnx = _cand("HPG", exchange="HOSE"), _cand("SHS", exchange="HNX")
    out = enrich_candidates_with_trailing_stop_and_history([hose, hnx], record_history=False)
    by = {c.symbol: c for c in out}
    for c in by.values():
        plan = calculate_retail_t25_position_size(RETAIL_REFERENCE_NAV_VND, c.price, c.stop_loss, 0.0, symbol=c.symbol)
        assert c.retail_order_shares == max(plan.target_shares, 100)
        assert c.retail_order_shares % 100 == 0
        assert c.slippage_est_pct == estimate_retail_slippage_pct(c.retail_order_shares, c.adv20_shares, c.price, c.exchange)
        assert c.slippage_est_pct < 0.88
        assert c.max_shares_capacity > c.retail_order_shares  # sức chứa quỹ vẫn giữ riêng
    assert by["SHS"].slippage_est_pct > by["HPG"].slippage_est_pct  # HNX bước 100đ


def test_scan_marks_hnx_symbols_and_uses_retail_slippage():
    scanner = FialdaScanner(username="u", password="p")
    scanner.token = "eyJhbGciOiJIUzI1NiJ9.live_test.sig"
    specs = {"HPG": 25.0, "SHS": 25.0}
    infos = {
        s: {
            "PriceInfo": {"currentPrice": p, "totalVal": 0.0},
            "DailyStatistic": {"avgVol20D": 50e9 / (p * 1000.0)},
            "ForeignTrade": {"totalForeignNetValue": 2e9},
        }
        for s, p in specs.items()
    }
    rating = {"rS1M": 60, "compositeRating": 70, "accDissRating": "A"}

    def top_symbols(vn_exchange=1, page_size=50):
        return [{"symbol": "SHS"}] if vn_exchange == 2 else [{"symbol": "HPG"}]

    with patch.object(scanner, "get_expert_buy_signals",
                      return_value={s: {"item1": True, "item2": p * 0.99, "item3": p * 1.01} for s, p in specs.items()}), \
         patch.object(scanner, "get_expert_value_surge", return_value=[]), \
         patch.object(scanner, "get_rrg_data", return_value={s: {"r": 102.0, "m": 101.5} for s in specs}), \
         patch.object(scanner, "get_market_top_symbols", side_effect=top_symbols), \
         patch.object(scanner, "get_stock_infos", return_value=infos), \
         patch.object(scanner, "get_recent_ohlcv_batch", return_value={}), \
         patch.object(scanner, "get_market_breadth", return_value={"advances": 200, "declines": 100, "noChange": 50}), \
         patch.object(scanner, "get_live_basis_points", return_value=1.0), \
         patch.object(scanner, "get_market_uptrend", return_value=None), \
         patch.object(scanner, "get_expert_rating", return_value=rating):
        res = scanner.scan_top_rockets(top_n=5, record_history=False)
    by = {c.symbol: c for c in res}
    assert set(by) == {"HPG", "SHS"}
    assert by["HPG"].exchange == "HOSE" and by["SHS"].exchange == "HNX"
    for c in res:
        assert c.retail_order_shares >= 100
        assert c.slippage_est_pct == estimate_retail_slippage_pct(c.retail_order_shares, c.adv20_shares, c.price, c.exchange)
        assert c.slippage_est_pct < 0.5


# ---------------------------------------------------------------- 5. Báo cáo ghi rõ "sức chứa quỹ" vs "lệnh nhỏ lẻ"
def test_reports_label_fund_capacity_and_retail_order_separately():
    c = enrich_candidates_with_trailing_stop_and_history([_cand()], record_history=False)[0]
    txt = format_top_5_report([c])
    md = format_top_5_markdown([c])
    for out in (txt, md):
        assert "Sức chứa quỹ (10% ADV20)" in out
        assert f"Trượt giá lệnh nhỏ lẻ" in out and f"{c.retail_order_shares:,d} cp" in out
        assert f"{c.slippage_est_pct:.2f}%" in out
    assert "KL mua tối đa" not in txt and "KL MUA MAX" not in txt
