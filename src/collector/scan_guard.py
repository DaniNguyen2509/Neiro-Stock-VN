"""Cong gio quet & chong quet trung giua cac nguon kich hoat (ADR-033, ADR-038).

Tach tu `fialda_scanner.py` (P3 audit 07/12/2026). Ham thuan: khong goi API, chi doc lich giao dich va
file moc `data/last_scan.json`. `fialda_scanner` re-export toan bo ten de code cu khong phai sua import.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Tuple

from src.risk_engine.signal_tracker import is_vn_trading_day

VN_TZ = timezone(timedelta(hours=7))


SCAN_WINDOW_START_MINUTE = 8 * 60 + 45   # 08:45: truoc phien ATO
SCAN_WINDOW_END_MINUTE = 20 * 60         # 20:00: sau lan chot so EOD 19:08


def scan_window_status(now_dt: datetime) -> Tuple[bool, str]:
    """Cong gio quet (ADR-033): chi quet trong ngay giao dich, 08:45–20:00 gio VN.

    Quet ngoai gio (cuoi tuan, ngay le, nua dem) lam ghi T0 sai ngay va ghi snapshot trung lap vao so cai.
    """
    now_vn = now_dt.astimezone(VN_TZ)
    if not is_vn_trading_day(now_vn.date()):
        return False, f"{now_vn:%Y-%m-%d} khong phai ngay giao dich (cuoi tuan / le)"
    minute = now_vn.hour * 60 + now_vn.minute
    if not (SCAN_WINDOW_START_MINUTE <= minute <= SCAN_WINDOW_END_MINUTE):
        return False, f"{now_vn:%H:%M} nam ngoai khung quet 08:45-20:00 gio VN"
    return True, "trong khung gio quet"


MIN_SCAN_INTERVAL_MINUTES = 20           # P1-6 (ADR-038): 2 lan quet bat dau cach nhau < 20 phut = trung
LAST_SCAN_FILE = Path("data/last_scan.json")


def recent_scan_status(
    now_dt: datetime,
    state_file: Path = LAST_SCAN_FILE,
    min_interval_minutes: float = MIN_SCAN_INTERVAL_MINUTES,
) -> Tuple[bool, str]:
    """Chong quet trung giua cac nguon kich hoat (P1-6, ADR-038).

    Nguon ngoai (:15/:45), GitHub schedule (tre 0-8 tieng) va Cloudflare Worker (:18/:48, neu redeploy) cung
    kich hoat 1 workflow. Concurrency group chay tuan tu va checkout main moi nhat, nen lan sau doc duoc moc
    thoi gian lan quet truoc. Thieu file / file loi / moc o tuong lai -> cho quet (khong bao gio chan nham vinh vien).
    """
    try:
        data = json.loads(Path(state_file).read_text(encoding="utf-8"))
        last = datetime.fromisoformat(str(data["started_at"]))
    except (OSError, ValueError, KeyError, TypeError):
        return True, "chua co moc lan quet truoc"
    if last.tzinfo is None:
        last = last.replace(tzinfo=VN_TZ)
    gap = (now_dt - last).total_seconds() / 60.0
    if 0 <= gap < min_interval_minutes:
        return False, (
            f"da quet luc {last.astimezone(VN_TZ):%H:%M} ({gap:.0f} phut truoc, nguon {data.get('trigger', '?')}) "
            f"< {min_interval_minutes:.0f} phut"
        )
    return True, f"lan quet truoc cach {gap:.0f} phut"


def record_scan_start(started_at: datetime, trigger: str, state_file: Path = LAST_SCAN_FILE) -> None:
    """Ghi moc bat dau lan quet vua hoan tat (chi goi sau khi quet xong, quet loi giua chung thi khong ghi)."""
    path = Path(state_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"started_at": started_at.astimezone(VN_TZ).isoformat(timespec="seconds"), "trigger": trigger}
    path.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")


def should_run_scan(
    now_dt: datetime,
    force: bool = False,
    state_file: Path = LAST_SCAN_FILE,
) -> Tuple[bool, str]:
    """Cong truoc khi quet: gio giao dich (ADR-033) roi chong trung (ADR-038). --force bo qua ca hai."""
    if force:
        return True, "chay tay --force"
    allowed, why = scan_window_status(now_dt)
    if not allowed:
        return False, why
    return recent_scan_status(now_dt, state_file)
