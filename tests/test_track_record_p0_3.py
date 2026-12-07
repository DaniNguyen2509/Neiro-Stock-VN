"""P0-3 (ADR-039): công bố hiệu quả thực tế từ sổ cái; chỉ coi là "đã chứng minh" khi đủ mẫu và KTC 95% > 0."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.collector.fialda_scanner import FialdaScanner, format_top_5_markdown
from src.hud.terminal import generate_terminal_html
from src.risk_engine.track_record import (
    MIN_CLOSED_TRADES_FOR_PROOF,
    compute_track_record,
    format_track_record_notice,
)


def _sig(pnl, status="TIME_OUT", closed=True, t0="2026-11-02 10:00:00", sid=None):
    return SimpleNamespace(pnl_pct=pnl, status=status, is_closed=closed, first_signal_date=t0,
                           signal_id=sid or f"X_{pnl}_{t0}", symbol="X")


def test_none_when_no_closed_trades():
    assert compute_track_record([_sig(5.0, closed=False)]) is None
    assert "CHƯA CÓ LỆNH ĐÃ ĐÓNG" in format_track_record_notice(None)


def test_stats_match_hand_calculation():
    sigs = [_sig(-3.0, "STOPPED_OUT"), _sig(-3.0, "STOPPED_OUT"), _sig(9.0, "TP2_REACHED", t0="2026-10-26 09:30:00"),
            _sig(1.0, "TIME_OUT", t0="2026-11-25 14:00:00"), _sig(7.0, closed=False)]
    tr = compute_track_record(sigs)
    assert tr.n_closed == 4
    assert tr.mean_pnl_pct == pytest.approx(1.0)
    assert tr.win_rate_pct == pytest.approx(50.0)
    assert tr.stop_loss_rate_pct == pytest.approx(50.0)
    assert (tr.first_t0, tr.last_t0) == ("2026-10-26", "2026-11-25")
    assert tr.ci_low_pct < tr.mean_pnl_pct < tr.ci_high_pct


def test_positive_mean_with_small_sample_is_not_proof():
    tr = compute_track_record([_sig(2.0 + (i % 3)) for i in range(MIN_CLOSED_TRADES_FOR_PROOF - 1)])
    assert tr.mean_pnl_pct > 0 and tr.ci_low_pct > 0
    assert tr.proven_positive is False
    assert format_track_record_notice(tr).startswith("⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG")


def test_proof_needs_enough_trades_and_ci_above_zero():
    good = compute_track_record([_sig(2.0 + (i % 3)) for i in range(MIN_CLOSED_TRADES_FOR_PROOF)])
    assert good.proven_positive is True
    assert format_track_record_notice(good).startswith("✅ HIỆU QUẢ THỰC TẾ")
    noisy = compute_track_record([_sig(20.0 if i % 2 else -19.0) for i in range(200)])
    assert noisy.mean_pnl_pct > 0 and noisy.ci_low_pct < 0 and noisy.proven_positive is False


def test_notice_reports_real_like_ledger_numbers():
    sigs = [_sig(-3.32, "STOPPED_OUT") for _ in range(70)] + [_sig(0.5, "TIME_OUT") for _ in range(23)] + \
           [_sig(10.45, "TP2_REACHED") for _ in range(2)]
    txt = format_track_record_notice(compute_track_record(sigs))
    assert "95 lệnh đã đóng" in txt and "PnL TB -2.11%/lệnh" in txt and "cắt lỗ 73.7%" in txt
    assert "KHÔNG phải khuyến nghị đầu tư" in txt and "ADR-039" in txt


def test_dashboard_shows_banner_from_closed_signals(tmp_path: Path):
    scanner = FialdaScanner(username="", password="")
    closed = {f"S{i}": _sig(-2.0, sid=f"S{i}") for i in range(3)}
    with patch.object(scanner, "get_company_news", return_value=[]), \
         patch.object(scanner, "get_company_events", return_value=[]), \
         patch.object(scanner, "get_income_statement", return_value=[]):
        out = tmp_path / "x.html"
        generate_terminal_html(output_path=str(out), fialda_candidates=[], top_n=0, active_signals=closed,
                               scanner=scanner, spot_deriv_override={"VN30_INDEX": 1800.0, "VN30F1M": 1801.0})
    html = out.read_text(encoding="utf-8")
    assert 'id="track-record-notice"' in html
    assert "3 lệnh đã đóng" in html and "CHƯA DƯƠNG" in html
    assert "OFI &amp; Volume Profile" not in html and "Học Thuật Stanford" not in html


def test_markdown_report_carries_notice():
    md = format_top_5_markdown([], None, [], scanner=None, track_record_notice="⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG: test")
    assert "> ⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG: test" in md


def test_scorecard_counts_archive_plus_just_closed_once(tmp_path: Path):
    from src.risk_engine.signal_tracker import ActiveSignal, SignalTracker

    def mk(sym, pnl, status, closed):
        return ActiveSignal(
            symbol=sym, first_signal_date="2026-11-03 10:00:00", last_updated="2026-11-10 10:00:00",
            entry_original=20.0, current_price=20.0, pnl_pct=pnl, holding_days=7, initial_stop_loss=19.0,
            current_stop_loss=19.0, tp1=21.6, tp2=22.6, status=status, buy_permission="BUY_OK", advice_note="",
            is_closed=closed, signal_id=f"{sym}_20261103_100000",
        )

    st = SignalTracker(signals_file=tmp_path / "active.jsonl", scorecard_file=tmp_path / "sc.md",
                       ml_dataset_file=tmp_path / "ml.csv", archive_file=tmp_path / "arch.jsonl")
    st._archive_closed_signal(mk("AAA", -4.0, "STOPPED_OUT", True))
    st._archive_closed_signal(mk("BBB", -2.0, "STOPPED_OUT", True))
    live = {"BBB": mk("BBB", -2.0, "STOPPED_OUT", True), "CCC": mk("CCC", 3.0, "ACTIVE", False)}
    md = st.generate_scorecard_markdown(live, "2026-12-07 15:00:00")
    assert "> ⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG: 2 lệnh đã đóng" in md
