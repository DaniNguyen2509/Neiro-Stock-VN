"""Hiệu quả thực tế của khuyến nghị (P0-3, ADR-039).

Tính từ các lệnh ĐÃ ĐÓNG trong sổ cái thật (`data/signal_history_ml.jsonl`), không dùng backtest hay dữ liệu giả lập.
Hệ thống chỉ được coi là "đã chứng minh kỳ vọng dương" khi có đủ mẫu và cận dưới khoảng tin cậy 95% > 0.
Cho tới lúc đó, dashboard và báo cáo luôn hiện cảnh báo kèm số liệu thật.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Any, Iterable, Optional

MIN_CLOSED_TRADES_FOR_PROOF = 100   # Dưới ngưỡng này không kết luận được dù trung bình dương
Z_95 = 1.96


@dataclass(frozen=True)
class TrackRecord:
    """Thống kê lệnh đã đóng. PnL tính theo % (đã gồm cách sổ cái ghi giá thoát)."""

    n_closed: int
    mean_pnl_pct: float
    win_rate_pct: float          # % lệnh đóng có PnL > 0
    stop_loss_rate_pct: float    # % lệnh đóng ở trạng thái STOPPED_OUT
    ci_low_pct: float            # Khoảng tin cậy 95% của PnL trung bình (xấp xỉ chuẩn)
    ci_high_pct: float
    first_t0: str
    last_t0: str

    @property
    def proven_positive(self) -> bool:
        return self.n_closed >= MIN_CLOSED_TRADES_FOR_PROOF and self.ci_low_pct > 0.0


def compute_track_record(signals: Iterable[Any]) -> Optional[TrackRecord]:
    """Thống kê các tín hiệu có `is_closed` = True. Không có lệnh đóng nào -> None."""
    from src.risk_engine.signal_tracker import evaluate_t0_signal_quality_and_diagnosis

    closed = [s for s in signals if getattr(s, "is_closed", False)]
    if not closed:
        return None
    # Cùng PnL đã chuẩn hóa theo giá thoát như bảng vị thế trên dashboard (STOPPED_OUT không bao giờ dương)
    pnl = [float(evaluate_t0_signal_quality_and_diagnosis(s)["effective_pnl_pct"]) for s in closed]
    n = len(pnl)
    mean = statistics.mean(pnl)
    half = Z_95 * statistics.stdev(pnl) / math.sqrt(n) if n >= 2 else float("inf")
    t0s = sorted(str(getattr(s, "first_signal_date", "") or "")[:10] for s in closed)
    return TrackRecord(
        n_closed=n,
        mean_pnl_pct=mean,
        win_rate_pct=sum(1 for p in pnl if p > 0) / n * 100.0,
        stop_loss_rate_pct=sum(1 for s in closed if getattr(s, "status", "") == "STOPPED_OUT") / n * 100.0,
        ci_low_pct=mean - half,
        ci_high_pct=mean + half,
        first_t0=t0s[0],
        last_t0=t0s[-1],
    )


def _fmt_t0(iso: str) -> str:
    parts = iso.split("-")
    return f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else iso


def format_track_record_notice(tr: Optional[TrackRecord]) -> str:
    """Một dòng công bố hiệu quả thực tế, dùng chung cho dashboard, báo cáo Markdown và scorecard."""
    if tr is None:
        return ("⚠️ CHƯA CÓ LỆNH ĐÃ ĐÓNG — hiệu quả thực tế chưa đo được. "
                "Thông tin tham khảo, không phải khuyến nghị đầu tư.")
    stats = (
        f"{tr.n_closed} lệnh đã đóng (T0 {_fmt_t0(tr.first_t0)}–{_fmt_t0(tr.last_t0)}): "
        f"PnL TB {tr.mean_pnl_pct:+.2f}%/lệnh (KTC 95% {tr.ci_low_pct:+.2f}…{tr.ci_high_pct:+.2f}%), "
        f"có lãi {tr.win_rate_pct:.1f}%, cắt lỗ {tr.stop_loss_rate_pct:.1f}%"
    )
    if tr.proven_positive:
        return f"✅ HIỆU QUẢ THỰC TẾ: {stats}."
    return (f"⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG: {stats}. Chiến lược chưa chứng minh kỳ vọng dương trên dữ liệu thật "
            "(ADR-039) — thông tin tham khảo, KHÔNG phải khuyến nghị đầu tư.")
