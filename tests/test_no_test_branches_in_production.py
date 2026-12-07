"""Audit P3: code production không được rẽ nhánh theo môi trường test (PYTEST_CURRENT_TEST, dò mock)."""

from pathlib import Path

from src.collector.ranking_history import RankingHistoryTracker
from src.risk_engine.signal_tracker import ActiveSignal, SignalTracker

SRC = Path(__file__).resolve().parent.parent / "src"
FORBIDDEN = ("PYTEST_CURRENT_TEST", '"assert_called"', "'assert_called'")


def test_production_code_has_no_test_detection_branches():
    hits = [
        f"{p.relative_to(SRC.parent)}:{i}"
        for p in SRC.rglob("*.py")
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if any(tok in line for tok in FORBIDDEN)
    ]
    assert hits == []


def test_default_trackers_write_to_isolated_dir_not_production_data(_isolate_production_data):
    real_data = SRC.parent / "data"
    before = {p.name: p.stat().st_mtime_ns for p in real_data.glob("*")} if real_data.exists() else {}

    st = SignalTracker()
    assert st.file_path.parent == _isolate_production_data
    sig = ActiveSignal(
        symbol="HPG", first_signal_date="2026-12-07 10:00:00", last_updated="2026-12-07 10:00:00",
        entry_original=25.0, current_price=25.0, pnl_pct=0.0, holding_days=0, initial_stop_loss=24.0,
        current_stop_loss=24.0, tp1=26.9, tp2=28.0, status="ACTIVE", buy_permission="BUY_OK", advice_note="",
    )
    st.save_active_signals({"HPG": sig})
    assert st.file_path.exists()
    assert set(st.load_active_signals()) == {"HPG"}

    rh = RankingHistoryTracker()
    assert rh.file_path.parent == _isolate_production_data

    after = {p.name: p.stat().st_mtime_ns for p in real_data.glob("*")} if real_data.exists() else {}
    assert after == before
