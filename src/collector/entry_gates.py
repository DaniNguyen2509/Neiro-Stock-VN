"""Cổng lọc vào lệnh 2 tầng MUA / WATCHLIST (ADR-035).

Một hàm thuần duy nhất (`evaluate_entry_gates`) quyết định mỗi mã trong pool quét thuộc tầng nào:

- ``BUY``: qua toàn bộ cổng, được phép phát tín hiệu mua mới (ghi sổ cái).
- ``WATCHLIST``: chỉ vướng một cổng "mềm" (phân phối, dưới nền POC có lực cầu, xa nền POC vừa phải).
  Hiển thị để theo dõi, **không** có quyền mua và **không** ghi sổ cái tín hiệu.
- ``REJECT``: vướng cổng cứng (EPS âm, penny, CAMEL yếu, thanh khoản thấp, thủng VAL, gãy nền sâu...).

Scanner production (`FialdaScanner.scan_top_rockets`) và công cụ replay lịch sử
(`src.backtesting.gate_replay`) dùng chung hàm này, nên số liệu kiểm định phản ánh đúng logic chạy thật.

Ngưỡng ADR-035 được chọn từ replay point-in-time 726 phiên thật (Entrade OHLCV 01/2024 – 12/2026),
chia In-Sample 2024–2025 / Out-of-Sample 2026; chi tiết trong docs/decisions/ADR-035.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

TIER_BUY = "BUY"
TIER_WATCHLIST = "WATCHLIST"
TIER_REJECT = "REJECT"

# Biến môi trường cho phép chủ dự án quay về bộ ngưỡng cũ (ADR-033) mà không cần sửa code.
ENTRY_GATE_POLICY_ENV = "NEIRO_ENTRY_GATE_POLICY"


@dataclass(frozen=True)
class EntryGatePolicy:
    """Bộ tham số cổng lọc vào lệnh (đơn vị giá: nghìn đồng; thanh khoản: tỷ đồng; khoảng cách POC: bội số ATR14)."""

    name: str
    min_price_k: float = 6.0                    # Penny: giá < 6,000đ bị loại (trừ tích lũy A/B + IBD >= 70)
    min_adtv_buy_billion: float = 10.0          # Thanh khoản ADTV20 tối thiểu để phát tín hiệu MUA
    max_atr_above_poc: float = 3.0              # MUA: giá không cao hơn POC quá N x ATR (chống mua đuổi)
    max_atr_below_poc: float = 2.0              # MUA: giá không thấp hơn POC quá N x ATR (chống bắt dao rơi)
    val_break_atr: float = 1.2                  # Thủng VAL quá N x ATR: loại cứng
    # --- Tầng WATCHLIST ---
    watch_atr_above_poc: float = 3.5            # Vùng xa nền (max_above, watch_above]: chỉ quan sát chờ nhịp chỉnh
    watch_atr_below_poc: float = 3.0            # Vùng dưới nền [-watch_below, -max_below): quan sát nếu có lực cầu
    watch_min_close_pos: float = 0.5            # Lực cầu: giá đóng ở nửa trên biên độ phiên
    watchlist_min_adtv_billion: float = 10.0    # Thanh khoản tối thiểu để được đưa vào watchlist
    distribution_watchlist_always: bool = True  # Mã bị chặn do phân phối -> watchlist cả khi cầu chì tắt

    def __post_init__(self) -> None:
        if self.watch_atr_above_poc < self.max_atr_above_poc:
            raise ValueError("watch_atr_above_poc phải >= max_atr_above_poc")
        if self.watch_atr_below_poc < self.max_atr_below_poc:
            raise ValueError("watch_atr_below_poc phải >= max_atr_below_poc")

    @property
    def liquidity_reject_code(self) -> str:
        """Mã lý do loại thanh khoản ghi kèm ngưỡng, ví dụ ``thanh_khoan_duoi_10ty``."""
        return f"thanh_khoan_duoi_{self.min_adtv_buy_billion:g}ty"


# Bộ ngưỡng trước ADR-035 (giữ để so sánh replay và làm phương án quay lui).
LEGACY_ADR033_POLICY = EntryGatePolicy(
    name="ADR-033",
    min_adtv_buy_billion=15.0,
    max_atr_above_poc=2.5,
    max_atr_below_poc=2.0,
    watch_atr_above_poc=2.5,
    watch_atr_below_poc=2.0,
    watchlist_min_adtv_billion=25.0,
    distribution_watchlist_always=False,
)

# Bộ ngưỡng ADR-035 (mặc định production).
ADAPTIVE_ADR035_POLICY = EntryGatePolicy(name="ADR-035")


def get_active_entry_gate_policy(env_value: Optional[str] = None) -> EntryGatePolicy:
    """Chọn bộ ngưỡng theo biến môi trường ``NEIRO_ENTRY_GATE_POLICY`` (``legacy``/``adr033`` -> bộ cũ)."""
    raw = env_value if env_value is not None else os.environ.get(ENTRY_GATE_POLICY_ENV, "")
    if raw.strip().lower() in {"legacy", "adr033", "adr-033"}:
        return LEGACY_ADR033_POLICY
    return ADAPTIVE_ADR035_POLICY


@dataclass(frozen=True)
class GateInput:
    """Dữ liệu đầu vào của một mã tại thời điểm quét."""

    price: float                          # Thị giá (nghìn đồng)
    adtv20_billion: float                 # ADTV20 (tỷ đồng)
    atr_14: float = 0.0
    poc_price: float = 0.0
    val_price: float = 0.0
    atr_dist_from_poc: float = 0.0        # (giá - POC) / ATR14
    close_pos_in_range: float = 0.65      # Vị trí giá trong biên độ phiên hôm nay (0 = đáy, 1 = đỉnh)
    eps_ttm: float = 0.0
    penny_exempt: bool = False            # Tích lũy A/B và IBD >= 70
    camel_weak: bool = False              # Ngân hàng CAMEL < 50 không có tín hiệu chân sóng A/B mạnh
    distribution_blocked: bool = False    # Phân phối Acc/Dist D/E hoặc dòng tiền NGUY HIỂM XẢ
    distribution_watchable: bool = False  # Giá >= 10, ngoại bán ròng >= -10 tỷ, IBD >= 60 hoặc RRG r >= 99.5
    macro_breaker: bool = False           # Cầu chì vĩ mô T+2.5 đang bật


@dataclass(frozen=True)
class GateDecision:
    """Kết quả xét cổng: tầng + mã lý do (rỗng khi BUY)."""

    tier: str
    reason: str = ""

    @property
    def is_buy(self) -> bool:
        return self.tier == TIER_BUY


def evaluate_entry_gates(x: GateInput, policy: EntryGatePolicy = ADAPTIVE_ADR035_POLICY) -> GateDecision:
    """Xét cổng lọc theo thứ tự: cổng cứng (loại) trước, cổng mềm (watchlist) sau.

    Thứ tự cổng cứng: EPS âm -> penny -> CAMEL yếu -> thanh khoản -> thủng VAL -> POC ngoài vùng watchlist
    -> phân phối không đủ chuẩn quan sát. Mã vướng cổng mềm nhận lý do của cổng mềm đầu tiên.
    """
    if x.eps_ttm < 0.0:
        return GateDecision(TIER_REJECT, "eps_am")
    if x.price < policy.min_price_k and not x.penny_exempt:
        return GateDecision(TIER_REJECT, "penny_duoi_6k")
    if x.camel_weak:
        return GateDecision(TIER_REJECT, "camel_yeu")
    if x.adtv20_billion < policy.min_adtv_buy_billion:
        return GateDecision(TIER_REJECT, policy.liquidity_reject_code)

    eff_atr = x.atr_14 if x.atr_14 > 0 else x.price * 0.035
    if x.val_price > 0 and x.price < x.val_price - policy.val_break_atr * eff_atr:
        return GateDecision(TIER_REJECT, "thung_val")

    soft_reasons = []
    has_poc = x.poc_price > 0
    dist = x.atr_dist_from_poc
    if has_poc and dist > policy.max_atr_above_poc:
        if dist <= policy.watch_atr_above_poc:
            soft_reasons.append("keo_xa_poc")
        else:
            return GateDecision(TIER_REJECT, "keo_xa_poc")
    if has_poc and dist < -policy.max_atr_below_poc:
        if dist >= -policy.watch_atr_below_poc and x.close_pos_in_range >= policy.watch_min_close_pos:
            soft_reasons.append("gay_nen_duoi_poc")
        else:
            return GateDecision(TIER_REJECT, "gay_nen_duoi_poc")

    if x.distribution_blocked:
        watch_allowed = x.distribution_watchable and (policy.distribution_watchlist_always or x.macro_breaker)
        if not watch_allowed:
            return GateDecision(TIER_REJECT, "phan_phoi_xa_hang")
        soft_reasons.append("phan_phoi_xa_hang")

    if soft_reasons:
        if x.adtv20_billion < policy.watchlist_min_adtv_billion:
            # Không đủ thanh khoản để theo dõi: loại theo lý do mềm đầu tiên (giữ dấu vết chẩn đoán)
            return GateDecision(TIER_REJECT, soft_reasons[0])
        return GateDecision(TIER_WATCHLIST, soft_reasons[0])
    return GateDecision(TIER_BUY, "")


# Nhãn hiển thị cho trader (badge dashboard / báo cáo) theo lý do watchlist
WATCHLIST_REASON_LABELS = {
    "phan_phoi_xa_hang": "PHÂN PHỐI / XẢ HÀNG",
    "gay_nen_duoi_poc": "DƯỚI NỀN POC – CHỜ XÁC NHẬN ĐÁY",
    "keo_xa_poc": "XA NỀN POC – CHỜ NHỊP CHỈNH",
}


def format_watchlist_badge(reason: str) -> str:
    """Badge công khai cho mã watchlist, giữ tiền tố '⛔ WATCHLIST QUAN SÁT' để tương thích dashboard."""
    label = WATCHLIST_REASON_LABELS.get(reason, "")
    if label:
        return f"⛔ WATCHLIST QUAN SÁT: {label} (CHƯA ĐỦ ĐIỂM MUA)"
    return "⛔ WATCHLIST QUAN SÁT (CHƯA ĐỦ ĐIỂM MUA)"
