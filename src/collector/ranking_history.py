"""Hệ thống Lưu trữ & Theo vết Lịch sử Xếp hạng Top Cổ phiếu (Ranking History Tracker).

Tuân thủ nghiêm ngặt Zero-Waste Mandate (< 15MB):
1. Ghi nhận chuỗi thời gian xếp hạng vào data/ranking_history.jsonl dạng nén JSON lines siêu nhẹ.
2. Tự động cắt tỉa (Rolling Window) duy trì tối đa 500 bản ghi (~30KB), không gây phình to ổ đĩa.
3. So sánh đối chiếu tự động với phiên trước:
   - Tính toán biến động thứ hạng (Delta Rank): +N (thăng hạng), -N (tụt hạng), 0 (giữ hạng).
   - Đánh dấu cổ phiếu mới toanh bứt phá vào bảng xếp hạng (NEW).
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class RankingSnapshot:
    """Snapshot dữ liệu xếp hạng của một cổ phiếu tại một thời điểm quét."""

    timestamp: str  # ISO 8601 (UTC+7)
    symbol: str
    rank: int
    score: float
    price: float
    signal_type: str
    stop_loss: float
    tp1: float
    tp2: float
    rr_ratio: float
    adtv20_billion: float
    watchlist: bool = False  # ADR-035: ma chi quan sat (khong co quyen mua) - de do chat luong watchlist ve sau


class RankingHistoryTracker:
    """Bộ theo dõi và lưu trữ lịch sử xếp hạng qua các phiên quét định kỳ."""

    DEFAULT_PATH = Path("data/ranking_history.jsonl")
    MAX_RECORDS = 500  # Giữ tối đa 500 bản ghi để dung lượng luôn < 50KB

    def __init__(self, history_file: Optional[Path] = None, max_records: int = MAX_RECORDS):
        self.file_path = Path(history_file) if history_file else self.DEFAULT_PATH
        self.max_records = max_records

    @staticmethod
    def current_vn_time_str() -> str:
        """Lấy chuỗi thời gian hiện tại theo giờ Việt Nam (UTC+7)."""
        vn_tz = timezone(timedelta(hours=7))
        return datetime.now(vn_tz).strftime("%Y-%m-%d %H:%M:%S")

    def record_snapshot(
        self,
        candidates: List[Any],
        timestamp: Optional[str] = None,
    ) -> int:
        """Ghi nhận snapshot danh sách ứng viên Top N vào file JSONL.

        Args:
            candidates: Danh sách FialdaCandidate hoặc đối tượng có các thuộc tính tương ứng.
            timestamp: Chuỗi thời gian quét (nếu None sẽ lấy giờ VN hiện tại).

        Returns:
            Số lượng bản ghi đã được ghi thành công.
        """
        if not candidates:
            return 0

        # Tuyệt đối không ghi đè dữ liệu lịch sử production khi đang chạy kiểm thử (pytest)
        import os
        if "PYTEST_CURRENT_TEST" in os.environ and self.file_path == self.DEFAULT_PATH:
            return 0

        ts = timestamp or self.current_vn_time_str()
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        new_records: List[Dict[str, Any]] = []
        for idx, c in enumerate(candidates, 1):
            snap = RankingSnapshot(
                timestamp=ts,
                symbol=getattr(c, "symbol", "UNKNOWN"),
                rank=idx,
                score=round(float(getattr(c, "ranking_score", 0.0)), 2),
                price=round(float(getattr(c, "price", 0.0)), 2),
                signal_type=str(getattr(c, "signal_type", "CHO_MUA")),
                stop_loss=round(float(getattr(c, "stop_loss", 0.0)), 2),
                tp1=round(float(getattr(c, "tp1", getattr(c, "entry_high", 0.0))), 2),
                tp2=round(float(getattr(c, "tp2", getattr(c, "target_1m", 0.0))), 2),
                rr_ratio=round(float(getattr(c, "rr_ratio", 2.5)), 2),
                adtv20_billion=round(float(getattr(c, "adtv20_billion", 25.0)), 1),
                watchlist=bool(getattr(c, "is_watchlist_only", False)),
            )
            new_records.append(asdict(snap))

        # Đọc các bản ghi hiện có
        existing_records = self.load_all_records()

        # Kiểm tra nếu bản ghi cuối cùng trong file thuộc phiên quét gần đây (< 30 phút)
        # thì thay thế batch đó thay vì tạo batch mới dày đặc trong cùng 1 phiên
        cur_dt = self.parse_time(ts)
        if existing_records and cur_dt:
            last_ts = existing_records[-1].get("timestamp")
            last_dt = self.parse_time(last_ts) if last_ts else None
            if last_dt and abs((cur_dt - last_dt).total_seconds()) < 1800:
                existing_records = [r for r in existing_records if r.get("timestamp") != last_ts]

        combined = existing_records + new_records

        # Cắt tỉa (Rolling Window) nếu vượt quá max_records
        if len(combined) > self.max_records:
            combined = combined[-self.max_records :]

        with open(self.file_path, "w", encoding="utf-8") as f:
            for item in combined:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        return len(new_records)

    @staticmethod
    def parse_time(ts_str: str) -> Optional[datetime]:
        """Chuyển đổi chuỗi timestamp thành datetime."""
        if not ts_str:
            return None
        # 1. Thu ISO 8601 (ho tro ca offset +07:00, Z, v.v.)
        try:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except Exception:
            pass

        # 2. Thu cac dinh dang chuoi truyen thong
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(ts_str, fmt)
            except Exception:
                pass
        return None

    def load_all_records(self) -> List[Dict[str, Any]]:
        """Đọc toàn bộ các bản ghi lịch sử từ file JSONL."""
        if not self.file_path.exists():
            return []

        records: List[Dict[str, Any]] = []
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        records.append(json.loads(line))
        except Exception:
            return []
        return records

    def get_last_scan_ranks(
        self,
        current_time: Optional[datetime] = None,
        session_gap_seconds: float = 1800.0,
    ) -> Dict[str, int]:
        """Lấy thứ hạng của các cổ phiếu trong phiên quét gần nhất trước đó.

        Nếu phiên gần nhất trong file quá gần (< 30 phút) so với hiện tại (cùng phiên đang chạy),
        sẽ lấy phiên trước đó nữa để làm mốc so sánh chuẩn mực ổn định.

        Returns:
            Dictionary {symbol: rank}.
        """
        records = self.load_all_records()
        if not records:
            return {}

        # Gom nhóm bản ghi theo từng timestamp duy nhất
        from collections import defaultdict
        session_batches = defaultdict(list)
        for r in records:
            ts = r.get("timestamp")
            if ts:
                session_batches[ts].append(r)

        # Lọc ra các session hợp lệ (có ít nhất 3 mã cổ phiếu)
        valid_timestamps = [ts for ts, items in session_batches.items() if len(items) >= 3]
        if not valid_timestamps:
            return {}

        ref_time = current_time or datetime.now()
        last_ts = valid_timestamps[-1]
        last_dt = self.parse_time(last_ts)

        # Harmonize timezone giua ref_time va last_dt de tranh TypeError
        if last_dt and ref_time:
            if ref_time.tzinfo is not None and last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=ref_time.tzinfo)
            elif ref_time.tzinfo is None and last_dt.tzinfo is not None:
                last_dt = last_dt.replace(tzinfo=None)

        # Nếu mốc cuối quá gần hiện tại (< 30 phút) và có từ 2 mốc trở lên,
        # mốc kỳ trước chuẩn mực phải là session trước đó nữa
        if len(valid_timestamps) >= 2 and last_dt and abs((ref_time - last_dt).total_seconds()) < session_gap_seconds:
            target_ts = valid_timestamps[-2]
        else:
            target_ts = last_ts

        target_batch = session_batches[target_ts]
        return {r["symbol"]: int(r["rank"]) for r in target_batch if "symbol" in r and "rank" in r}

    def calculate_rank_changes(
        self,
        current_candidates: List[Any],
        use_last_batch: bool = True,
        current_time: Optional[datetime] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Tính toán biến động thứ hạng (Delta Rank) giữa danh sách hiện tại và phiên trước.

        So sánh rank hiện tại với rank gần nhất đã ghi trong lịch sử.
        Nếu mã tạm rớt khỏi Top 20 ở phiên quét gần nhất nhưng đã từng xuất hiện
        trong lịch sử trước đó, sẽ fallback so sánh với lần xuất hiện cuối cùng
        thay vì gán nhãn MỚI gây hiểu lầm.

        Args:
            current_candidates: Danh sách ứng viên hiện tại.
            use_last_batch: True để so sánh với phiên gần nhất đã lưu.
            current_time: Thời điểm tham chiếu để kiểm tra Session Debounce 30 phút.

        Returns:
            Dictionary map: {symbol: {'delta_rank': int|None, 'status': str, 'badge': str, 'prev_rank': int|None}}.
        """
        prev_ranks = self.get_last_scan_ranks(current_time=current_time) if use_last_batch else {}

        # Xay dung ban do thu hang gan nhat cho TAT CA ma tu toan bo lich su
        # (fallback khi ma tam rot khoi Top20 phien truoc nhung da tung xuat hien)
        all_latest_ranks: Dict[str, int] = {}
        if use_last_batch:
            for r in self.load_all_records():
                sym_r = r.get("symbol")
                if sym_r and "rank" in r:
                    all_latest_ranks[sym_r] = int(r["rank"])

        results: Dict[str, Dict[str, Any]] = {}

        for idx, c in enumerate(current_candidates, 1):
            sym = getattr(c, "symbol", "")
            if not sym:
                continue

            current_rank = idx
            # Uu tien phien quet gan nhat, fallback toan bo lich su
            prev_rank = prev_ranks.get(sym)
            if prev_rank is None:
                prev_rank = all_latest_ranks.get(sym)

            if prev_rank is not None:
                # prev_rank = 5, current_rank = 2 -> thăng hạng +3 bậc
                delta = prev_rank - current_rank
                if delta > 0:
                    status = "UP"
                    badge = f"↗ +{delta}"
                elif delta < 0:
                    status = "DOWN"
                    badge = f"↘ {delta}"
                else:
                    status = "SAME"
                    badge = "="
                results[sym] = {
                    "delta_rank": delta,
                    "status": status,
                    "badge": badge,
                    "prev_rank": prev_rank,
                }
            else:
                # Ma chua tung xuat hien trong bat ky phien quet nao truoc do
                results[sym] = {
                    "delta_rank": None,
                    "status": "NEW",
                    "badge": "🆕 MỚI",
                    "prev_rank": None,
                }

        return results

    def get_symbol_timeline(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Truy xuất chuỗi lịch sử biến động thứ hạng của một mã cổ phiếu cụ thể."""
        records = self.load_all_records()
        sym_records = [r for r in records if r.get("symbol") == symbol.upper()]
        return sym_records[-limit:]
