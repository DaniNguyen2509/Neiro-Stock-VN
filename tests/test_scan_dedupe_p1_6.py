"""P1-6 (ADR-038): nhiều nguồn kích hoạt cùng workflow quét -> mỗi khung chỉ quét 1 lần (cách nhau >= 20 phút)."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.collector.fialda_scanner import (
    MIN_SCAN_INTERVAL_MINUTES,
    record_scan_start,
    recent_scan_status,
    should_run_scan,
)

VN = timezone(timedelta(hours=7))
MON_1015 = datetime(2026, 12, 7, 10, 15, tzinfo=VN)  # Thứ Hai, trong giờ quét


def test_interval_is_20_minutes():
    assert MIN_SCAN_INTERVAL_MINUTES == 20


def test_no_state_file_allows_scan(tmp_path: Path):
    ok, why = recent_scan_status(MON_1015, tmp_path / "missing.json")
    assert ok and "chua co" in why


@pytest.mark.parametrize("minutes_ago,allowed", [(0, False), (2, False), (19.9, False), (20, True), (30, True), (600, True)])
def test_blocks_only_within_interval(tmp_path: Path, minutes_ago, allowed):
    state = tmp_path / "last_scan.json"
    record_scan_start(MON_1015 - timedelta(minutes=minutes_ago), "workflow_dispatch", state)
    ok, why = recent_scan_status(MON_1015, state)
    assert ok is allowed
    if not allowed:
        assert "workflow_dispatch" in why and "< 20 phut" in why


def test_corrupt_or_future_state_never_blocks(tmp_path: Path):
    state = tmp_path / "last_scan.json"
    state.write_text("{not json", encoding="utf-8")
    assert recent_scan_status(MON_1015, state)[0] is True
    state.write_text(json.dumps({"trigger": "x"}), encoding="utf-8")  # thiếu started_at
    assert recent_scan_status(MON_1015, state)[0] is True
    record_scan_start(MON_1015 + timedelta(hours=2), "schedule", state)  # đồng hồ lệch -> mốc ở tương lai
    assert recent_scan_status(MON_1015, state)[0] is True


def test_naive_timestamp_is_read_as_vietnam_time(tmp_path: Path):
    state = tmp_path / "last_scan.json"
    state.write_text(json.dumps({"started_at": "2026-12-07T10:05:00", "trigger": "schedule"}), encoding="utf-8")
    assert recent_scan_status(MON_1015, state)[0] is False


def test_record_writes_vietnam_iso_and_trigger(tmp_path: Path):
    state = tmp_path / "sub" / "last_scan.json"
    record_scan_start(datetime(2026, 12, 7, 3, 15, tzinfo=timezone.utc), "repository_dispatch", state)
    data = json.loads(state.read_text(encoding="utf-8"))
    assert data == {"started_at": "2026-12-07T10:15:00+07:00", "trigger": "repository_dispatch"}


def test_should_run_scan_applies_window_then_dedupe_and_force_bypasses_both(tmp_path: Path):
    state = tmp_path / "last_scan.json"
    sat = datetime(2026, 12, 5, 10, 15, tzinfo=VN)
    assert should_run_scan(sat, state_file=state)[0] is False  # cuối tuần: cổng giờ ADR-033
    assert should_run_scan(MON_1015, state_file=state)[0] is True
    record_scan_start(MON_1015, "workflow_dispatch", state)
    late_schedule = MON_1015 + timedelta(minutes=3)  # GitHub schedule/Worker tới sau 3 phút
    assert should_run_scan(late_schedule, state_file=state)[0] is False
    assert should_run_scan(late_schedule, force=True, state_file=state) == (True, "chay tay --force")
    assert should_run_scan(sat, force=True, state_file=state)[0] is True
    assert should_run_scan(MON_1015 + timedelta(minutes=30), state_file=state)[0] is True  # khung kế tiếp


def test_replay_of_real_duplicate_pair_from_2026_12_04(tmp_path: Path):
    """04/12/2026: nguồn ngoài 13:45:35 VN rồi GitHub schedule 13:47:41 -> lần 2 phải bị bỏ qua."""
    state = tmp_path / "last_scan.json"
    first = datetime(2026, 12, 4, 13, 45, 35, tzinfo=VN)
    second = datetime(2026, 12, 4, 13, 47, 41, tzinfo=VN)
    assert should_run_scan(first, state_file=state)[0] is True
    record_scan_start(first, "workflow_dispatch", state)
    assert should_run_scan(second, state_file=state)[0] is False


def test_workflow_commits_state_file_and_passes_trigger():
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "scanner_and_pages.yml").read_text(encoding="utf-8")
    assert "data/last_scan.json" in wf
    assert "NEIRO_SCAN_TRIGGER: ${{ github.event_name }}" in wf
    assert 'if [ -e "$f" ]; then git add "$f"; fi' in wf
