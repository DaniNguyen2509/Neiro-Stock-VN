"""Time-stop theo trạng thái thị trường (ADR-036) — một nguồn sự thật cho sổ cái live và bộ replay.

ADR-024 tất toán mọi vị thế sau 7 phiên nếu lãi < 3%. Replay dữ liệu thật 2024–2026 cho thấy luật này
cắt sớm nhiều lệnh khi thị trường khỏe (VN-Index trên MA50) nhưng lại bảo vệ vốn tốt khi thị trường yếu.
ADR-036 giữ nguyên luật ADR-024 khi thị trường yếu / không rõ, và chỉ nới khi VN-Index trên MA50.

Quay lui về ADR-024 không cần sửa code: đặt biến môi trường NEIRO_TIME_STOP_POLICY=legacy.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional, Sequence

TIME_STOP_POLICY_ENV = "NEIRO_TIME_STOP_POLICY"


@dataclass(frozen=True)
class TimeStopRule:
    """Tất toán khi đã nắm giữ >= min_sessions phiên giao dịch thực mà lãi (%) < min_gain_pct."""

    min_sessions: int
    min_gain_pct: float

    def __post_init__(self) -> None:
        if self.min_sessions < 2:
            raise ValueError("Time-stop không được kích hoạt trước khi hàng về (T+2, ADR-032)")

    def triggered(self, sessions: int, pnl_pct: float) -> bool:
        return sessions >= self.min_sessions and pnl_pct < self.min_gain_pct

    @property
    def label(self) -> str:
        return f"{self.min_sessions} phiên & lãi < {self.min_gain_pct:+g}%"


@dataclass(frozen=True)
class TimeStopPolicy:
    """Luật time-stop theo trạng thái VN-Index; thiếu dữ liệu thị trường -> dùng luật thị trường yếu (thận trọng)."""

    name: str
    uptrend_rule: TimeStopRule
    downtrend_rule: TimeStopRule
    regime_ma_sessions: int = 50

    def rule_for(self, market_uptrend: Optional[bool]) -> TimeStopRule:
        return self.uptrend_rule if market_uptrend is True else self.downtrend_rule


ADR024_RULE = TimeStopRule(min_sessions=7, min_gain_pct=3.0)
LEGACY_ADR024_POLICY = TimeStopPolicy(name="ADR-024", uptrend_rule=ADR024_RULE, downtrend_rule=ADR024_RULE)
REGIME_ADR036_POLICY = TimeStopPolicy(
    name="ADR-036",
    uptrend_rule=TimeStopRule(min_sessions=7, min_gain_pct=0.0),
    downtrend_rule=ADR024_RULE,
)


def get_active_time_stop_policy(env_value: Optional[str] = None) -> TimeStopPolicy:
    """Luật đang hiệu lực: mặc định ADR-036; `legacy` / `adr024` / `adr-024` quay lui ADR-024."""
    raw = os.environ.get(TIME_STOP_POLICY_ENV, "") if env_value is None else env_value
    if raw.strip().lower() in ("legacy", "adr024", "adr-024"):
        return LEGACY_ADR024_POLICY
    return REGIME_ADR036_POLICY


def is_market_uptrend(closes: Sequence[Optional[float]], ma_sessions: int = 50) -> Optional[bool]:
    """VN-Index đóng cửa phiên gần nhất > SMA(ma_sessions) của chính nó. Không đủ dữ liệu -> None (không rõ)."""
    vals = [float(x) for x in closes if x is not None and float(x) > 0]
    if ma_sessions < 2 or len(vals) < ma_sessions:
        return None
    window = vals[-ma_sessions:]
    return vals[-1] > sum(window) / ma_sessions


def regime_label(market_uptrend: Optional[bool], ma_sessions: int = 50) -> str:
    if market_uptrend is True:
        return f"VN-Index trên MA{ma_sessions}"
    if market_uptrend is False:
        return f"VN-Index dưới MA{ma_sessions}"
    return "chưa rõ xu hướng VN-Index"
