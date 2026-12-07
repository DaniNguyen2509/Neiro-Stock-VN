"""Kiểm thử ADR-035: cổng lọc vào lệnh 2 tầng MUA / WATCHLIST và công cụ replay cổng lọc trên nến ngày.

Dữ liệu trong file này là fixture nhỏ dựng tay để kiểm tra đúng từng quy tắc (biên ngưỡng, T+2.5, nhãn TP1);
KHÔNG dùng để kết luận hiệu quả chiến lược — kết luận lấy từ `python -m src.backtesting.gate_replay --real-data`.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from src.collector.entry_gates import (
    ADAPTIVE_ADR035_POLICY,
    LEGACY_ADR033_POLICY,
    TIER_BUY,
    TIER_REJECT,
    TIER_WATCHLIST,
    EntryGatePolicy,
    GateInput,
    evaluate_entry_gates,
    format_watchlist_badge,
    get_active_entry_gate_policy,
)

VN_TZ = timezone(timedelta(hours=7))
NEW = ADAPTIVE_ADR035_POLICY
OLD = LEGACY_ADR033_POLICY


def _gi(**kw) -> GateInput:
    base = dict(price=25.0, adtv20_billion=50.0, atr_14=0.8, poc_price=25.0, val_price=24.0,
                atr_dist_from_poc=0.0, close_pos_in_range=0.6)
    base.update(kw)
    return GateInput(**base)


# ---------------------------------------------------------------- 1. Biên ngưỡng ADR-035
def test_liquidity_floor_is_10_billion_for_buy():
    d = evaluate_entry_gates(_gi(adtv20_billion=9.99), NEW)
    assert (d.tier, d.reason) == (TIER_REJECT, "thanh_khoan_duoi_10ty")
    assert evaluate_entry_gates(_gi(adtv20_billion=10.0), NEW).tier == TIER_BUY
    # Bộ cũ vẫn loại 12 tỷ
    old = evaluate_entry_gates(_gi(adtv20_billion=12.0), OLD)
    assert (old.tier, old.reason) == (TIER_REJECT, "thanh_khoan_duoi_15ty")


@pytest.mark.parametrize(
    "dist, close_pos, tier, reason",
    [
        (3.0, 0.6, TIER_BUY, ""),                       # trần MUA mới 3.0 ATR (cũ 2.5)
        (3.2, 0.1, TIER_WATCHLIST, "keo_xa_poc"),       # (3.0, 3.5]: chỉ quan sát, chờ nhịp chỉnh
        (3.6, 0.9, TIER_REJECT, "keo_xa_poc"),          # quá 3.5 ATR: loại
        (-2.0, 0.1, TIER_BUY, ""),                      # sàn MUA giữ -2.0 ATR (chống bắt dao rơi)
        (-2.5, 0.6, TIER_WATCHLIST, "gay_nen_duoi_poc"),  # dưới nền nhưng đóng cửa nửa trên biên độ
        (-2.5, 0.3, TIER_REJECT, "gay_nen_duoi_poc"),   # dưới nền, không có lực cầu
        (-3.2, 0.9, TIER_REJECT, "gay_nen_duoi_poc"),   # gãy nền sâu: loại
    ],
)
def test_poc_zones(dist, close_pos, tier, reason):
    # VAL thấp để không vướng cổng thủng VAL
    d = evaluate_entry_gates(_gi(atr_dist_from_poc=dist, close_pos_in_range=close_pos, val_price=10.0), NEW)
    assert (d.tier, d.reason) == (tier, reason)


def test_old_policy_has_no_soft_zones():
    for dist in (2.6, 3.2, -2.1, -2.5):
        d = evaluate_entry_gates(_gi(atr_dist_from_poc=dist, close_pos_in_range=0.9, val_price=10.0), OLD)
        assert d.tier == TIER_REJECT


def test_val_break_is_hard_even_inside_soft_zone():
    # Giá 20 < VAL 22 - 1.2 x ATR 0.8 = 21.04 -> loại cứng dù vị trí POC thuộc vùng watchlist
    d = evaluate_entry_gates(_gi(price=20.0, val_price=22.0, atr_dist_from_poc=-2.5, close_pos_in_range=0.9), NEW)
    assert (d.tier, d.reason) == (TIER_REJECT, "thung_val")


def test_hard_gates_unchanged():
    assert evaluate_entry_gates(_gi(eps_ttm=-100.0), NEW).reason == "eps_am"
    assert evaluate_entry_gates(_gi(price=5.5), NEW).reason == "penny_duoi_6k"
    assert evaluate_entry_gates(_gi(price=5.5, penny_exempt=True, val_price=0.0), NEW).tier == TIER_BUY
    assert evaluate_entry_gates(_gi(camel_weak=True), NEW).reason == "camel_yeu"


# ---------------------------------------------------------------- 2. Cổng phân phối: không nới cho MUA
def test_distribution_never_becomes_buy():
    for policy in (NEW, OLD):
        for breaker in (False, True):
            d = evaluate_entry_gates(
                _gi(distribution_blocked=True, distribution_watchable=True, macro_breaker=breaker), policy,
            )
            assert d.tier != TIER_BUY


def test_distribution_goes_to_watchlist_even_when_breaker_off():
    d = evaluate_entry_gates(_gi(distribution_blocked=True, distribution_watchable=True, macro_breaker=False), NEW)
    assert (d.tier, d.reason) == (TIER_WATCHLIST, "phan_phoi_xa_hang")
    # Bộ cũ: cầu chì tắt -> loại (đây chính là nguyên nhân TOP 0 lúc 11:52 ngày 07/12/2026)
    d_old = evaluate_entry_gates(_gi(distribution_blocked=True, distribution_watchable=True, macro_breaker=False), OLD)
    assert (d_old.tier, d_old.reason) == (TIER_REJECT, "phan_phoi_xa_hang")


def test_distribution_not_watchable_is_rejected():
    d = evaluate_entry_gates(_gi(distribution_blocked=True, distribution_watchable=False), NEW)
    assert (d.tier, d.reason) == (TIER_REJECT, "phan_phoi_xa_hang")


def test_legacy_breaker_watchlist_needs_25_billion():
    kw = dict(distribution_blocked=True, distribution_watchable=True, macro_breaker=True)
    assert evaluate_entry_gates(_gi(adtv20_billion=30.0, **kw), OLD).tier == TIER_WATCHLIST
    assert evaluate_entry_gates(_gi(adtv20_billion=20.0, **kw), OLD).tier == TIER_REJECT


# ---------------------------------------------------------------- 3. Cấu hình
def test_policy_env_switch_and_validation():
    assert get_active_entry_gate_policy("legacy") is OLD
    assert get_active_entry_gate_policy("ADR033") is OLD
    assert get_active_entry_gate_policy("") is NEW
    with pytest.raises(ValueError):
        EntryGatePolicy(name="sai", max_atr_above_poc=3.0, watch_atr_above_poc=2.0)


def test_watchlist_badge_keeps_dashboard_prefix():
    assert format_watchlist_badge("phan_phoi_xa_hang").startswith("⛔ WATCHLIST QUAN SÁT")
    assert "PHÂN PHỐI" in format_watchlist_badge("phan_phoi_xa_hang")
    assert format_watchlist_badge("") == "⛔ WATCHLIST QUAN SÁT (CHƯA ĐỦ ĐIỂM MUA)"


# ---------------------------------------------------------------- 4. Tích hợp scanner (Fialda giả lập bằng mock)
def _scan(symbol_specs: dict, policy=None, breadth=None):
    from src.collector.fialda_scanner import FialdaScanner

    scanner = FialdaScanner(username="u", password="p")
    scanner.token = "eyJhbGciOiJIUzI1NiJ9.live_test.sig"
    if policy is not None:
        scanner.entry_gate_policy = policy
    infos = {
        sym: {
            "PriceInfo": {"currentPrice": spec["price"], "totalVal": 0.0},
            "DailyStatistic": {"avgVol20D": spec["adtv_billion"] * 1e9 / (spec["price"] * 1000.0)},
            "ForeignTrade": {"totalForeignNetValue": spec.get("foreign_billion", 2.0) * 1e9},
        }
        for sym, spec in symbol_specs.items()
    }
    surge = [s for s, spec in symbol_specs.items() if spec.get("surge")]
    cho_mua = {s: {"item1": True, "item2": spec["price"] * 0.99, "item3": spec["price"] * 1.01}
               for s, spec in symbol_specs.items() if not spec.get("surge")}
    ratings = {s: spec["rating"] for s, spec in symbol_specs.items()}
    with patch.object(scanner, "get_expert_buy_signals", return_value=cho_mua), \
         patch.object(scanner, "get_expert_value_surge", return_value=surge), \
         patch.object(scanner, "get_rrg_data", return_value={s: {"r": 102.0, "m": 101.5} for s in symbol_specs}), \
         patch.object(scanner, "get_market_top_symbols", return_value=[]), \
         patch.object(scanner, "get_stock_infos", return_value=infos), \
         patch.object(scanner, "get_recent_ohlcv_batch", return_value={}), \
         patch.object(scanner, "get_market_breadth", return_value=breadth or {"advances": 200, "declines": 100, "noChange": 50}), \
         patch.object(scanner, "get_live_basis_points", return_value=1.0), \
         patch.object(scanner, "get_expert_rating", side_effect=lambda s: ratings[s]):
        res = scanner.scan_top_rockets(top_n=5, record_history=False)
    return scanner, res


E_RATED_HIGH_SCORE = {"rS1M": 95, "compositeRating": 99, "accDissRating": "E"}
A_RATED = {"rS1M": 60, "compositeRating": 70, "accDissRating": "A"}


def test_scanner_shows_distribution_name_as_watchlist_when_breaker_off():
    scanner, res = _scan({"VCB": {"price": 50.0, "adtv_billion": 200.0, "rating": E_RATED_HIGH_SCORE, "surge": True}})
    assert [c.symbol for c in res] == ["VCB"]
    c = res[0]
    assert c.is_watchlist_only and c.watchlist_reason == "phan_phoi_xa_hang"
    assert c.buy_permission == "EXTENDED_NO_CHASING"
    assert c.anti_fomo_badge.startswith("⛔ WATCHLIST QUAN SÁT: PHÂN PHỐI")
    assert scanner.last_watchlist_details == {"VCB": "phan_phoi_xa_hang"}
    assert scanner.last_reject_reasons == {}


def test_scanner_legacy_policy_reproduces_top0():
    scanner, res = _scan(
        {"VCB": {"price": 50.0, "adtv_billion": 200.0, "rating": E_RATED_HIGH_SCORE, "surge": True}}, policy=OLD,
    )
    assert res == []
    assert scanner.last_reject_details == {"VCB": "phan_phoi_xa_hang"}


def test_scanner_buy_names_rank_before_watchlist(capsys):
    scanner, res = _scan({
        "VCB": {"price": 50.0, "adtv_billion": 200.0, "rating": E_RATED_HIGH_SCORE, "surge": True},
        # 12 tỷ: bộ mới cho MUA, bộ cũ loại; rating thấp để điểm xếp hạng thấp hơn mã watchlist
        "HPG": {"price": 22.0, "adtv_billion": 12.0, "rating": {"rS1M": 10, "compositeRating": 10, "accDissRating": "C"},
                "surge": True},
    })
    assert [c.symbol for c in res] == ["HPG", "VCB"]
    assert res[0].is_watchlist_only is False and res[1].is_watchlist_only is True
    assert res[1].ranking_score > res[0].ranking_score  # watchlist điểm cao hơn vẫn xếp sau mã MUA
    out = capsys.readouterr().out
    assert "1 ma MUA, 1 ma WATCHLIST" in out and "Ly do watchlist: phan_phoi_xa_hang=1" in out


def test_watchlist_is_never_written_as_new_ledger_signal(tmp_path: Path):
    from src.risk_engine.signal_tracker import SignalTracker

    _, res = _scan({"VCB": {"price": 50.0, "adtv_billion": 200.0, "rating": E_RATED_HIGH_SCORE, "surge": True}})
    st = SignalTracker(
        signals_file=tmp_path / "active.jsonl", scorecard_file=tmp_path / "sc.md",
        ml_dataset_file=tmp_path / "ml.csv", archive_file=tmp_path / "hist.jsonl",
    )
    st.update_signals(res, current_time=datetime(2026, 12, 7, 11, 52, tzinfo=VN_TZ))
    assert st.load_active_signals() == {}


def test_scan_titles_split_buy_and_watchlist():
    from src.collector.fialda_scanner import FialdaCandidate, format_scan_title, split_buy_and_watchlist_counts

    def _c(sym, watch):
        return FialdaCandidate(symbol=sym, price=20.0, signal_type="DOT_BIEN_GIA_TRI", entry_low=19.8, entry_high=20.2,
                               stop_loss=19.0, target_1m=25.0, rs_1m=50, composite_rating=50, acc_diss_rating="C",
                               rrg_r=100.0, rrg_m=100.0, foreign_net_value_billion=0.0, ranking_score=20.0,
                               catalyst="", is_watchlist_only=watch)

    assert split_buy_and_watchlist_counts([_c("A", False), _c("B", True)]) == (1, 1)
    assert format_scan_title([_c("A", False)]).startswith("TOP 1 SIÊU CỔ PHIẾU")
    assert format_scan_title([_c("A", False), _c("B", True)]).startswith("TOP 1 SIÊU CỔ PHIẾU + 1 MÃ WATCHLIST")
    assert format_scan_title([_c("B", True)]).startswith("KHÔNG CÓ MÃ ĐỦ CHUẨN MUA — 1 MÃ WATCHLIST")


def test_ranking_snapshot_records_watchlist_flag(tmp_path: Path):
    from src.collector.ranking_history import RankingHistoryTracker

    _, res = _scan({
        "VCB": {"price": 50.0, "adtv_billion": 200.0, "rating": E_RATED_HIGH_SCORE, "surge": True},
        "HPG": {"price": 22.0, "adtv_billion": 30.0, "rating": A_RATED},
    })
    tr = RankingHistoryTracker(history_file=tmp_path / "rh.jsonl")
    tr.record_snapshot(res, timestamp="2026-12-07 11:52:00")
    flags = {r["symbol"]: r["watchlist"] for r in tr.load_all_records()}
    assert flags == {"HPG": False, "VCB": True}


# ---------------------------------------------------------------- 5. Mô phỏng thoát lệnh trên nến ngày (gate_replay)
from src.backtesting.gate_replay import (  # noqa: E402
    DailySeries,
    ReplayObservation,
    evaluate_policy,
    simulate_t25_exit,
)


def _series(rows):
    """rows: list (o, h, l, c); phiên 0 là T0."""
    return DailySeries(
        t=[None] * len(rows), o=[r[0] for r in rows], h=[r[1] for r in rows], l=[r[2] for r in rows],
        c=[r[3] for r in rows], v=[1e6] * len(rows),
    )


def test_exit_respects_t25_freeze_then_true_low_stop():
    # T0=20, SL=19, TP1=21.5, TP2=22.5. T+1 đáy 18 (chưa có hàng -> giữ). T+2 đóng 19.5 > SL -> giữ.
    # T+3 đáy 18.9 <= SL -> cắt lỗ tại SL.
    s = _series([(20, 20, 20, 20), (19.5, 19.6, 18.0, 19.2), (19.3, 19.8, 18.5, 19.5), (19.4, 19.5, 18.9, 19.0)])
    r = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5)
    assert (r.outcome, r.exit_price, r.sessions_held, r.tp1_hit) == ("STOP_LOSS", 19.0, 3, False)
    assert r.pnl_net == pytest.approx(19.0 / 20.0 - 1 - 0.004)


def test_exit_gap_down_fills_at_open_and_t2_uses_close():
    s = _series([(20, 20, 20, 20), (20, 20.2, 19.8, 20.0), (19.2, 19.5, 18.0, 18.8)])
    r = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5)
    assert (r.outcome, r.exit_price, r.sessions_held) == ("STOP_LOSS", 18.8, 2)   # T+2: thoát theo giá đóng
    s3 = _series([(20, 20, 20, 20), (20, 20.2, 19.8, 20.0), (20, 20.1, 19.6, 19.9), (18.5, 18.7, 18.2, 18.4)])
    r3 = simulate_t25_exit(s3, 0, 20.0, 19.0, 21.5, 22.5)
    assert (r3.outcome, r3.exit_price) == ("STOP_LOSS", 18.5)                     # gap giảm: khớp giá mở cửa


def test_exit_tp2_waits_for_settlement_and_tp1_label():
    # T+1 vọt qua TP2 nhưng chưa có hàng -> chưa chốt; T+2 đóng >= TP2 -> WIN_TP2
    s = _series([(20, 20, 20, 20), (21, 23.0, 21, 22.8), (22.8, 23.0, 22.6, 22.7)])
    r = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5)
    assert (r.outcome, r.exit_price, r.sessions_held, r.tp1_hit) == ("WIN_TP2", 22.5, 2, True)
    # Chạm TP1 rồi đi ngang dưới +3% tới phiên 7 -> nhãn WIN_TP1 (time-stop)
    rows = [(20, 20, 20, 20), (20.5, 21.6, 20.4, 21.0)] + [(20.4, 20.5, 20.3, 20.4)] * 6
    r2 = simulate_t25_exit(_series(rows), 0, 20.0, 19.0, 21.5, 22.5)
    assert (r2.outcome, r2.sessions_held, r2.tp1_hit) == ("WIN_TP1", 7, True)


def test_exit_same_day_stop_and_tp1_counts_as_loss_and_none_without_future():
    s = _series([(20, 20, 20, 20), (20, 20.1, 19.9, 20.0), (20, 20.1, 19.9, 20.0), (20, 21.6, 18.9, 19.5)])
    r = simulate_t25_exit(s, 0, 20.0, 19.0, 21.5, 22.5)
    assert (r.outcome, r.tp1_hit) == ("STOP_LOSS", False)
    assert simulate_t25_exit(_series([(20, 20, 20, 20), (20, 20.1, 19.9, 20.0)]), 0, 20.0, 19.0, 21.5, 22.5) is None


def test_evaluate_policy_counts_tiers_and_quality():
    from src.backtesting.gate_replay import ExitResult

    def ob(day, sym, adtv, dist, pnl, outcome, tp1):
        return ReplayObservation(
            day=day, symbol=sym,
            gate_input=_gi(adtv20_billion=adtv, atr_dist_from_poc=dist, close_pos_in_range=0.6, val_price=10.0),
            proxy_score=0.0, exit=ExitResult(outcome, 0.0, 0, 3, tp1, pnl), fwd_returns={3: 0.01, 5: 0.02, 10: 0.03},
        )

    panel = [
        ob("2026-01-05", "AAA", 50.0, 0.0, 0.05, "WIN_TP2", True),     # MUA ở cả 2 bộ ngưỡng
        ob("2026-01-05", "BBB", 12.0, 0.0, -0.05, "STOP_LOSS", False),  # 12 tỷ: chỉ bộ mới MUA
        ob("2026-01-06", "CCC", 50.0, -2.5, 0.01, "TIME_OUT", False),   # vùng dưới nền có lực cầu: watchlist bộ mới
    ]
    new = evaluate_policy(panel, NEW, ("2026-01-01", "2027-01-01"), mc_orders=2)
    old = evaluate_policy(panel, OLD, ("2026-01-01", "2027-01-01"), mc_orders=2)
    assert (new.trades, new.buy_per_session, new.watch_per_session) == (2, 1.0, 0.5)
    assert new.win_tp1_pct == 50.0 and new.stop_loss_pct == 50.0 and new.pnl_net_pct == pytest.approx(0.0)
    assert (old.trades, old.buy_per_session, old.zero_buy_session_pct) == (1, 0.5, 50.0)
    assert old.win_tp1_pct == 100.0 and old.pnl_net_pct == pytest.approx(5.0)
    assert new.fwd[10] == pytest.approx(3.0)


# ---------------------------------------------------------------- 6. Tầng hiển thị dashboard (audit Tầng 1 + Tầng 3)
def test_dashboard_title_and_badges_split_buy_and_watchlist(tmp_path: Path):
    from src.collector.fialda_scanner import FialdaCandidate, enrich_candidates_with_trailing_stop_and_history
    from src.hud.terminal import generate_terminal_html

    def _c(sym, watch, reason=""):
        return FialdaCandidate(
            symbol=sym, price=20.0, signal_type="DOT_BIEN_GIA_TRI", entry_low=19.8, entry_high=20.2, stop_loss=19.0,
            target_1m=25.0, rs_1m=60, composite_rating=70, acc_diss_rating="E" if watch else "A", rrg_r=101.0,
            rrg_m=101.0, foreign_net_value_billion=1.0, ranking_score=50.0, catalyst="", atr_14=0.6,
            poc_price=20.0, val_price=19.5, is_watchlist_only=watch, watchlist_reason=reason,
        )

    cands = enrich_candidates_with_trailing_stop_and_history(
        [_c("AAA", False), _c("BBB", True, "gay_nen_duoi_poc")],
        basis_points=1.0, market_breadth_pct=57.0, record_history=False,
    )
    out = tmp_path / "hud.html"
    generate_terminal_html(
        output_path=str(out), fialda_candidates=cands, top_n=20, active_signals={},
        market_breadth={"advances": 200, "declines": 100, "noChange": 50},
    )
    html = out.read_text(encoding="utf-8")
    assert "TOP 1 SIÊU CỔ PHIẾU + 1 MÃ WATCHLIST QUAN SÁT" in html
    assert "⛔ WATCHLIST QUAN SÁT: DƯỚI NỀN POC – CHỜ XÁC NHẬN ĐÁY" in html
    assert "TOP 2 SIÊU CỔ PHIẾU" not in html  # không gọi mã watchlist là siêu cổ phiếu
