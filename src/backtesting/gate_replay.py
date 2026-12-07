"""Replay point-in-time cổng lọc vào lệnh trên dữ liệu OHLCV THẬT (ADR-035).

Mục đích: so sánh các bộ ngưỡng cổng lọc (`EntryGatePolicy`) bằng đúng hàm production
`evaluate_entry_gates` + `analyze_microstructure_ohlcv` + Stop/TP production, trên lịch sử giá thật Entrade.

Nguyên tắc chống nhìn trước (zero look-ahead):
- Đặc trưng của phiên d chỉ dùng nến <= d (cửa sổ 35 ngày lịch như `FialdaScanner.get_recent_ohlcv`).
- Giá T0 = giá đóng cửa phiên d (mô phỏng lần quét cuối phiên). Kết quả chỉ dùng nến > d.

Giới hạn (ghi rõ trong báo cáo, KHÔNG che giấu):
- Không có lịch sử Fialda (tín hiệu chờ mua, xếp hạng IBD / Acc-Dist, khối ngoại theo mã) nên:
  * Pool mỗi phiên là pool THAY THẾ (proxy) dựng từ OHLCV: Top 35 giá trị giao dịch + đột biến giá trị
    (GTGD >= 2 x ADTV20, tăng giá) + Top 25 RRG leading (RS 20 phiên vs VN-Index >= 100.5 và động lượng 5 phiên >= 100.5).
  * Cổng phân phối, EPS, CAMEL không replay được (coi như không chặn) — được đánh giá riêng bằng sổ cái thật.
- Thoát lệnh mô phỏng trên nến ngày theo luật ADR-032/033 + time-stop ADR-036 (xem `simulate_t25_exit`),
  phí khứ hồi 0.4%. Đặt NEIRO_TIME_STOP_POLICY=legacy để tái lập số liệu ADR-035 (time-stop ADR-024).

Chạy: ``python -m src.backtesting.gate_replay --real-data``
So sánh time-stop ADR-024 vs ADR-036 (ADR-036): ``python -m src.backtesting.gate_replay --real-data --compare-time-stop``
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from src.collector.entry_gates import (
    ADAPTIVE_ADR035_POLICY,
    LEGACY_ADR033_POLICY,
    TIER_BUY,
    TIER_WATCHLIST,
    EntryGatePolicy,
    GateInput,
    evaluate_entry_gates,
)
from src.collector.fialda_scanner import analyze_microstructure_ohlcv
from src.risk_engine.time_stop import (
    LEGACY_ADR024_POLICY,
    REGIME_ADR036_POLICY,
    TimeStopPolicy,
    get_active_time_stop_policy,
    is_market_uptrend,
)
from src.risk_engine.trailing_stop import calculate_t25_structural_stop_loss, calculate_take_profit_levels

ROUND_TRIP_COST = 0.004      # Phí + thuế khứ hồi (khớp enrich_candidates_with_trailing_stop_and_history)
MAX_HOLDING_SESSIONS = 20    # SignalTracker.MAX_HOLDING_DAYS
LOOKBACK_CALENDAR_DAYS = 35  # FialdaScanner.get_recent_ohlcv(lookback_days=35)

# Vũ trụ bổ sung: các mã có mặt trong pool quét Fialda thật ngày 07/12/2026 (gồm cả mã kém thanh khoản / penny)
# để pool thay thế có đủ đại diện cho những mã bị cổng lọc loại.
REPLAY_EXTRA_UNIVERSE: Tuple[str, ...] = tuple(
    """ACB BAL BID BSR CII CIP CPA CTG DCR DFF DVC DXP EME FPT GDW GEX GVR HDB HES HNB HPG HSG KBC KDH KHG KLB KOS
    LLM LPS MBB MSB NAC NAP NVL PCB PDR PHS PNG PNJ POW PVD SDY SHB SSI STB SZC TAB TCB TNC TPB TSD VBG VCB VCI VEA
    VGR VHM VIB VIX VND VNM VOS VPB VSC VXT YTC BCM BVH GAS LPB MSN MWG PLX SAB SSB VIC VJC VRE EIB OCB DXG DIG CEO
    HHV LCG VCG HAH ORS BSI FTS AGR EVF DPG PC1 HDG NT2 GEG DGW PET ANV VHC IDI ASM HQC ITA SCR TCH NKG TLH SMC VGC
    PHR DPR KSB HT1 BCC DRC CSV LAS TNG MSH TCM VGT GIL HAX SIP TIP LHG NTL CRE""".split()
)


@dataclass
class DailySeries:
    """Chuỗi nến ngày căn theo trục VN-Index; None = mã không giao dịch phiên đó."""

    t: List[Optional[float]]
    o: List[Optional[float]]
    h: List[Optional[float]]
    l: List[Optional[float]]
    c: List[Optional[float]]
    v: List[Optional[float]]


@dataclass
class ExitResult:
    """Kết quả mô phỏng một tín hiệu theo luật thoát production."""

    outcome: str            # STOP_LOSS / WIN_TP2 / WIN_TP1 / TIME_OUT
    exit_price: float
    exit_index: int         # Chỉ số phiên thoát lệnh trên trục ngày
    sessions_held: int
    tp1_hit: bool
    pnl_net: float          # Tỷ lệ (0.01 = 1%) sau phí khứ hồi


@dataclass
class ReplayObservation:
    """Một mã trong pool tại một phiên, kèm đặc trưng T0 và kết quả tương lai thật."""

    day: str
    symbol: str
    gate_input: GateInput
    proxy_score: float
    exit: Optional[ExitResult]
    fwd_returns: Dict[int, Optional[float]] = field(default_factory=dict)
    # Tham số lệnh để mô phỏng lại thoát lệnh với luật time-stop khác (ADR-036); -1 = không có
    entry_index: int = -1
    stop_loss: float = 0.0
    tp1: float = 0.0
    tp2: float = 0.0


@dataclass
class PolicyMetrics:
    """Chỉ số tổng hợp của một bộ ngưỡng trên một giai đoạn."""

    policy: str
    period: str
    sessions: int
    buy_per_session: float
    watch_per_session: float
    zero_buy_session_pct: float
    trades: int
    win_tp1_pct: float
    pnl_net_pct: float
    stop_loss_pct: float
    mdd_pct: float          # MDD trung bình Monte Carlo (danh mục 5 vị thế x 20% NAV)
    fwd: Dict[int, float] = field(default_factory=dict)
    nav_return_pct: float = 0.0   # Lợi nhuận danh mục cuối kỳ trung bình Monte Carlo (cùng mô hình 5 vị thế)
    avg_sessions_held: float = 0.0


def simulate_t25_exit(
    series: DailySeries,
    i0: int,
    entry: float,
    stop_loss: float,
    tp1: float,
    tp2: float,
    cost: float = ROUND_TRIP_COST,
    time_stop: Optional[TimeStopPolicy] = None,
    market_uptrend: Optional[Sequence[Optional[bool]]] = None,
) -> Optional[ExitResult]:
    """Mô phỏng thoát lệnh trên nến ngày theo luật production. Trả None nếu chưa đủ dữ liệu tương lai.

    - T+1: hàng chưa về (ADR-032) — không bán dù thủng SL hay chạm TP2.
    - T+2: hàng về phiên chiều, chỉ xét giá đóng cửa (đáy ngày có thể hình thành buổi sáng khi chưa có hàng).
    - Từ T+3: True-Low SL (đáy ngày <= SL) khớp tại min(SL, giá mở cửa) khi gap; SL hòa vốn chỉ xét giá đóng.
    - Giá đóng >= TP1 -> dời SL về hòa vốn; chạm TP2 (khi đã có hàng) -> chốt tại TP2.
    - Nhãn thắng = đã chạm TP1 trước khi bị cắt lỗ (ADR-032); ngày vừa thủng SL vừa chạm TP1 tính là thua (thận trọng).
    - Time-stop theo `time_stop` (mặc định luật đang hiệu lực, ADR-036): luật chọn theo xu hướng VN-Index
      tại chính phiên xét (`market_uptrend[j]`, point-in-time); không có chuỗi xu hướng -> luật thị trường yếu
      (= ADR-024: >= 7 phiên và lãi < 3%). Tối đa 20 phiên.
    """
    policy = time_stop or get_active_time_stop_policy()
    stop = stop_loss
    touched = False
    k = 0
    n = len(series.c)
    for j in range(i0 + 1, n):
        c = series.c[j]
        if c is None:
            continue
        k += 1
        o = series.o[j] if series.o[j] is not None else c
        h = series.h[j] if series.h[j] is not None else c
        low = series.l[j] if series.l[j] is not None else c

        def _done(outcome: str, px: float, win: bool) -> ExitResult:
            return ExitResult(outcome, px, j, k, win, px / entry - 1.0 - cost)  # noqa: B023 (goi ngay trong vong lap)

        if k == 2:
            if c < stop:
                return _done("STOP_LOSS", min(stop, c), touched)
            if c >= tp2:
                return _done("WIN_TP2", tp2, True)
        elif k >= 3:
            if stop >= entry:
                if c < stop:
                    return _done("STOP_LOSS", c, touched)
            elif low <= stop:
                return _done("STOP_LOSS", min(stop, o), touched)
            if h >= tp2:
                return _done("WIN_TP2", max(tp2, o), True)
        if h >= tp1:
            touched = True
        if c >= tp1:
            stop = max(stop, entry)
        gain_pct = (c / entry - 1.0) * 100.0
        uptrend = market_uptrend[j] if market_uptrend is not None and j < len(market_uptrend) else None
        if k >= 2 and policy.rule_for(uptrend).triggered(k, gain_pct):
            return _done("WIN_TP1" if touched else "TIME_OUT", c, touched)
        if k >= MAX_HOLDING_SESSIONS:
            return _done("WIN_TP1" if touched else "TIME_OUT", c, touched)
    return None


def _forward_return(series: DailySeries, i0: int, sessions: int) -> Optional[float]:
    k = 0
    for j in range(i0 + 1, len(series.c)):
        if series.c[j] is None:
            continue
        k += 1
        if k == sessions:
            return series.c[j] / series.c[i0] - 1.0
    return None


def proxy_ranking_score(in_surge: bool, in_rrg: bool, atr_dist_from_poc: float) -> float:
    """Phần điểm xếp hạng production tính được từ OHLCV: đột biến GT +30, RRG leading +25, phạt xa POC > 1.8 ATR."""
    score = (30.0 if in_surge else 0.0) + (25.0 if in_rrg else 0.0)
    if atr_dist_from_poc > 1.8:
        score -= (atr_dist_from_poc - 1.8) * 8.0
    return score


def market_uptrend_series(vnindex_close: Sequence[float], ma_sessions: int = 50) -> List[Optional[bool]]:
    """Xu hướng VN-Index point-in-time mỗi phiên: đóng cửa > SMA(ma_sessions) tính đến chính phiên đó."""
    return [is_market_uptrend(vnindex_close[: i + 1], ma_sessions) for i in range(len(vnindex_close))]


def build_replay_panel(
    dates: Sequence[date],
    bars: Dict[str, DailySeries],
    vnindex_close: Sequence[float],
    eval_start: date = date(2024, 1, 2),
    progress: bool = False,
    time_stop: Optional[TimeStopPolicy] = None,
) -> List[ReplayObservation]:
    """Dựng bảng quan sát point-in-time: pool thay thế mỗi phiên + đặc trưng cổng lọc + kết quả tương lai."""
    panel: List[ReplayObservation] = []
    ts_policy = time_stop or get_active_time_stop_policy()
    uptrend = market_uptrend_series(vnindex_close, ts_policy.regime_ma_sessions)
    start_i = next((i for i, d in enumerate(dates) if d >= eval_start), len(dates))
    start_i = max(start_i, 26)
    for i in range(start_i, len(dates)):
        live = [s for s, b in bars.items() if b.c[i] is not None and b.v[i] and b.c[i - 25] is not None]
        if not live:
            continue
        value = {s: bars[s].c[i] * bars[s].v[i] for s in live}

        def _adtv_raw(s: str) -> float:
            vals = [bars[s].c[j] * bars[s].v[j] for j in range(i - 19, i + 1) if bars[s].c[j] is not None and bars[s].v[j]]  # noqa: B023 (goi ngay trong vong lap)
            return sum(vals) / len(vals) if vals else 0.0

        top_value = set(sorted(live, key=lambda s: -value[s])[:35])
        surge = set()
        rrg_scores: List[Tuple[str, float]] = []
        for s in live:
            b = bars[s]
            prev = b.c[i - 1]
            adtv_raw = _adtv_raw(s)
            if adtv_raw > 0 and value[s] >= 2.0 * adtv_raw and prev is not None and b.c[i] > prev:
                surge.add(s)
            c20, c5, c25 = b.c[i - 20], b.c[i - 5], b.c[i - 25]
            if None in (c20, c5, c25):
                continue
            rs_now = (b.c[i] / c20) / (vnindex_close[i] / vnindex_close[i - 20]) * 100.0
            rs_prev = (c5 / c25) / (vnindex_close[i - 5] / vnindex_close[i - 25]) * 100.0
            momentum = rs_now / rs_prev * 100.0
            if rs_now >= 100.5 and momentum >= 100.5:
                rrg_scores.append((s, rs_now + momentum))
        rrg_top = {s for s, _ in sorted(rrg_scores, key=lambda x: -x[1])[:25]}

        window_start = dates[i] - timedelta(days=LOOKBACK_CALENDAR_DAYS)
        for s in sorted(top_value | surge | rrg_top):
            b = bars[s]
            idx = [j for j in range(max(0, i - 30), i + 1) if dates[j] > window_start and b.c[j] is not None]
            ohlcv = {
                "t": [b.t[j] for j in idx], "o": [b.o[j] for j in idx], "h": [b.h[j] for j in idx],
                "l": [b.l[j] for j in idx], "c": [b.c[j] for j in idx], "v": [b.v[j] for j in idx],
            }
            price = b.c[i]
            micro = analyze_microstructure_ohlcv(s, price, ohlcv, now_dt=None)
            if not micro:
                continue
            eff_atr = micro["atr_14"] if micro["atr_14"] > 0 else price * 0.035
            support = micro["val_price"] if micro["val_price"] > 0 else (micro["swing_low_10d"] or None)
            sl = calculate_t25_structural_stop_loss(entry_price=price, atr_14=eff_atr, structural_support=support)
            tp1, tp2, _ = calculate_take_profit_levels(price, sl, 1.5, 2.5, ROUND_TRIP_COST)
            gi = GateInput(
                price=price,
                adtv20_billion=micro["adtv20_billion"],
                atr_14=micro["atr_14"],
                poc_price=micro["poc_price"],
                val_price=micro["val_price"],
                atr_dist_from_poc=micro["atr_dist_from_poc"],
                close_pos_in_range=micro["close_pos_in_range"],
            )
            panel.append(ReplayObservation(
                day=dates[i].isoformat(),
                symbol=s,
                gate_input=gi,
                proxy_score=proxy_ranking_score(s in surge, s in rrg_top, micro["atr_dist_from_poc"]),
                exit=simulate_t25_exit(b, i, price, sl, tp1, tp2, time_stop=ts_policy, market_uptrend=uptrend),
                fwd_returns={n: _forward_return(b, i, n) for n in (3, 5, 10)},
                entry_index=i,
                stop_loss=sl,
                tp1=tp1,
                tp2=tp2,
            ))
        if progress and i % 100 == 0:
            print(f"[GateReplay] {dates[i]}: pool {len(top_value | surge | rrg_top)} mã, tích lũy {len(panel)} quan sát")
    return panel


def _portfolio_mdd(
    days: Sequence[str],
    day_index: Dict[str, int],
    selections: Dict[str, List[ReplayObservation]],
    order_key: Callable[[ReplayObservation], float],
    slots: int = 5,
    weight: float = 0.2,
) -> Tuple[float, float]:
    """(MDD %, lợi nhuận cuối kỳ %) của danh mục tối đa `slots` vị thế x `weight` NAV, NAV ghi nhận khi đóng lệnh."""
    nav = peak = 1.0
    mdd = 0.0
    open_pos: List[Tuple[int, float, str]] = []
    for d in days:
        di = day_index[d]
        keep = []
        for e in open_pos:
            if e[0] <= di:
                nav += weight * e[1]
            else:
                keep.append(e)
        open_pos = keep
        peak = max(peak, nav)
        mdd = min(mdd, nav / peak - 1.0)
        held = {e[2] for e in open_pos}
        for ob in sorted(selections.get(d, []), key=order_key):
            if len(open_pos) >= slots:
                break
            if ob.symbol in held or ob.exit is None:
                continue
            open_pos.append((ob.exit.exit_index, ob.exit.pnl_net, ob.symbol))
            held.add(ob.symbol)
    for e in open_pos:
        nav += weight * e[1]
    peak = max(peak, nav)
    return min(mdd, nav / peak - 1.0) * 100.0, (nav - 1.0) * 100.0


def evaluate_policy(
    panel: Sequence[ReplayObservation],
    policy: EntryGatePolicy,
    period: Tuple[str, str],
    period_label: str = "",
    mc_orders: int = 30,
) -> PolicyMetrics:
    """Áp bộ ngưỡng lên bảng quan sát trong [period[0], period[1]) và tính chỉ số chất lượng + MDD Monte Carlo."""
    sub = [ob for ob in panel if period[0] <= ob.day < period[1]]
    days = sorted({ob.day for ob in sub})
    if not days:
        raise ValueError(f"Không có phiên nào trong giai đoạn {period}")
    by_day: Dict[str, List[ReplayObservation]] = {d: [] for d in days}
    for ob in sub:
        by_day[ob.day].append(ob)
    # Trục phiên của bảng quan sát (exit_index của ExitResult nằm trên trục dữ liệu -> quy đổi ở _remap_exits)
    all_days_sorted = sorted({ob.day for ob in panel})
    day_index = {d: n for n, d in enumerate(all_days_sorted)}
    selections: Dict[str, List[ReplayObservation]] = {}
    n_buy: List[int] = []
    n_watch: List[int] = []
    for d in days:
        buy, watch = [], []
        for ob in by_day[d]:
            tier = evaluate_entry_gates(ob.gate_input, policy).tier
            if tier == TIER_BUY:
                buy.append(ob)
            elif tier == TIER_WATCHLIST:
                watch.append(ob)
        selections[d] = buy
        n_buy.append(len(buy))
        n_watch.append(len(watch))
    trades = [ob for d in days for ob in selections[d] if ob.exit is not None]
    if not trades:
        raise ValueError("Bộ ngưỡng không chọn được lệnh nào có kết quả")

    offset_map = _exit_index_offset(panel, all_days_sorted)
    remapped = _remap_exits(selections, offset_map)
    mdds, navs = [], []
    for seed in range(max(mc_orders, 1)):
        rnd = random.Random(seed)
        keys: Dict[Tuple[str, str], float] = {}
        mdd, nav_ret = _portfolio_mdd(
            days, day_index, remapped,
            lambda ob: keys.setdefault((ob.day, ob.symbol), rnd.random()),  # noqa: B023 (goi ngay trong vong lap)
        )
        mdds.append(mdd)
        navs.append(nav_ret)
    fwd = {}
    for n in (3, 5, 10):
        vals = [ob.fwd_returns.get(n) for d in days for ob in selections[d] if ob.fwd_returns.get(n) is not None]
        fwd[n] = statistics.mean(vals) * 100.0 if vals else 0.0
    return PolicyMetrics(
        policy=policy.name,
        period=period_label or f"{period[0]}..{period[1]}",
        sessions=len(days),
        buy_per_session=statistics.mean(n_buy),
        watch_per_session=statistics.mean(n_watch),
        zero_buy_session_pct=sum(1 for x in n_buy if x == 0) / len(n_buy) * 100.0,
        trades=len(trades),
        win_tp1_pct=sum(1 for t in trades if t.exit.tp1_hit) / len(trades) * 100.0,
        pnl_net_pct=statistics.mean(t.exit.pnl_net for t in trades) * 100.0,
        stop_loss_pct=sum(1 for t in trades if t.exit.outcome == "STOP_LOSS") / len(trades) * 100.0,
        mdd_pct=statistics.mean(mdds),
        fwd=fwd,
        nav_return_pct=statistics.mean(navs),
        avg_sessions_held=statistics.mean(t.exit.sessions_held for t in trades),
    )


def _exit_index_offset(panel: Sequence[ReplayObservation], all_days_sorted: Sequence[str]) -> Dict[Tuple[str, str], int]:
    """Ánh xạ (ngày, mã) -> chỉ số phiên thoát lệnh trên trục phiên của bảng quan sát."""
    pos = {d: n for n, d in enumerate(all_days_sorted)}
    out: Dict[Tuple[str, str], int] = {}
    for ob in panel:
        if ob.exit is not None:
            out[(ob.day, ob.symbol)] = pos[ob.day] + ob.exit.sessions_held
    return out


def _remap_exits(
    selections: Dict[str, List[ReplayObservation]],
    offset_map: Dict[Tuple[str, str], int],
) -> Dict[str, List[ReplayObservation]]:
    remapped: Dict[str, List[ReplayObservation]] = {}
    for d, obs in selections.items():
        lst = []
        for ob in obs:
            if ob.exit is None:
                continue
            ex = ExitResult(
                ob.exit.outcome, ob.exit.exit_price, offset_map[(ob.day, ob.symbol)],
                ob.exit.sessions_held, ob.exit.tp1_hit, ob.exit.pnl_net,
            )
            lst.append(ReplayObservation(
                ob.day, ob.symbol, ob.gate_input, ob.proxy_score, ex, ob.fwd_returns,
                ob.entry_index, ob.stop_loss, ob.tp1, ob.tp2,
            ))
        remapped[d] = lst
    return remapped


def resimulate_exits(
    panel: Sequence[ReplayObservation],
    bars: Dict[str, DailySeries],
    vnindex_close: Sequence[float],
    time_stop: TimeStopPolicy,
) -> List[ReplayObservation]:
    """Mô phỏng lại thoát lệnh của cùng bảng quan sát với một luật time-stop khác (cùng điểm vào, SL, TP)."""
    uptrend = market_uptrend_series(vnindex_close, time_stop.regime_ma_sessions)
    out: List[ReplayObservation] = []
    for ob in panel:
        if ob.entry_index < 0 or ob.symbol not in bars:
            out.append(ob)
            continue
        ex = simulate_t25_exit(
            bars[ob.symbol], ob.entry_index, ob.gate_input.price, ob.stop_loss, ob.tp1, ob.tp2,
            time_stop=time_stop, market_uptrend=uptrend,
        )
        out.append(replace(ob, exit=ex))
    return out


def format_time_stop_comparison(rows: Sequence[PolicyMetrics]) -> str:
    header = (
        f"{'Giai đoạn':<10} {'Time-stop':<9} {'Lệnh':>6} {'Win TP1':>8} {'PnL ròng':>9} {'SL%':>6} "
        f"{'Giữ TB':>7} {'NAV MC':>8} {'MDD MC':>7}"
    )
    out = [header, "-" * len(header)]
    for m in rows:
        out.append(
            f"{m.period:<10} {m.policy:<9} {m.trades:6d} {m.win_tp1_pct:7.1f}% {m.pnl_net_pct:+8.2f}% "
            f"{m.stop_loss_pct:5.1f}% {m.avg_sessions_held:6.1f}p {m.nav_return_pct:+7.1f}% {m.mdd_pct:+6.1f}%"
        )
    return "\n".join(out)


def load_real_daily_bars(
    symbols: Iterable[str],
    start_date: str = "2023-06-01",
) -> Tuple[List[date], Dict[str, DailySeries], List[float]]:
    """Tải nến ngày thật từ Entrade (trên RAM, không ghi đĩa) và căn theo trục VN-Index."""
    from src.backtesting.historical_data import fetch_real_historical_market_data_2024_2026

    stock_bars, vni_bars, _ = fetch_real_historical_market_data_2024_2026(
        symbols=sorted(set(symbols)), start_date_str=start_date, use_mock_fallback=False,
    )
    dates = [date.fromisoformat(b.date) for b in vni_bars]
    vni_close = [float(b.close) for b in vni_bars]
    series: Dict[str, DailySeries] = {}
    for sym, bl in stock_bars.items():
        ds = DailySeries([], [], [], [], [], [])
        for d, b in zip(dates, bl):
            traded = b.volume and b.volume > 0
            ds.t.append(None)
            ds.o.append(float(b.open) if traded else None)
            ds.h.append(float(b.high) if traded else None)
            ds.l.append(float(b.low) if traded else None)
            ds.c.append(float(b.close) if traded else None)
            ds.v.append(float(b.volume) if traded else None)
        series[sym] = ds
    return dates, series, vni_close


def default_replay_universe(data_dir: Path = Path("data")) -> List[str]:
    """Vũ trụ replay: rổ mặc định + mã từng xuất hiện trong sổ cái / lịch sử xếp hạng thật + pool Fialda 07/12/2026."""
    from src.backtesting.historical_data import DEFAULT_REAL_UNIVERSE_SYMBOLS

    syms = set(DEFAULT_REAL_UNIVERSE_SYMBOLS) | set(REPLAY_EXTRA_UNIVERSE)
    for name in ("ranking_history.jsonl", "signal_history_ml.jsonl", "active_signals.jsonl"):
        path = data_dir / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                sym = str(json.loads(line).get("symbol", ""))
            except ValueError:
                continue
            if len(sym) == 3 and sym.isalpha():
                syms.add(sym.upper())
    return sorted(syms)


def format_comparison(rows: Sequence[PolicyMetrics]) -> str:
    header = (
        f"{'Giai đoạn':<10} {'Bộ ngưỡng':<9} {'MUA/phiên':>9} {'WATCH/phiên':>11} {'Lệnh':>6} {'Win TP1':>8} "
        f"{'PnL ròng':>9} {'SL%':>6} {'MDD MC':>7} {'T+3':>6} {'T+5':>6} {'T+10':>6}"
    )
    out = [header, "-" * len(header)]
    for m in rows:
        out.append(
            f"{m.period:<10} {m.policy:<9} {m.buy_per_session:9.2f} {m.watch_per_session:11.2f} {m.trades:6d} "
            f"{m.win_tp1_pct:7.1f}% {m.pnl_net_pct:+8.2f}% {m.stop_loss_pct:5.1f}% {m.mdd_pct:+6.1f}% "
            f"{m.fwd[3]:+5.2f}% {m.fwd[5]:+5.2f}% {m.fwd[10]:+5.2f}%"
        )
    return "\n".join(out)


PERIODS: Tuple[Tuple[str, Tuple[str, str]], ...] = (
    ("IS 24-25", ("2024-01-01", "2026-01-01")),
    ("OOS 2026", ("2026-01-01", "2027-01-01")),
    ("TOÀN KỲ", ("2024-01-01", "2027-01-01")),
)


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Replay cổng lọc vào lệnh ADR-033 vs ADR-035 trên OHLCV thật")
    parser.add_argument("--real-data", action="store_true", help="Bắt buộc: tải OHLCV thật từ Entrade (không có chế độ dữ liệu giả)")
    parser.add_argument("--start", default="2023-06-01", help="Ngày bắt đầu tải dữ liệu (cần >= 7 tháng warm-up trước 2024)")
    parser.add_argument("--mc-orders", type=int, default=30, help="Số hoán vị Monte Carlo khi tính MDD danh mục")
    parser.add_argument(
        "--compare-time-stop", action="store_true",
        help="ADR-036: so sánh time-stop ADR-024 vs ADR-036 trên tập lệnh MUA ADR-035",
    )
    args = parser.parse_args(argv)
    if not args.real_data:
        print("[GateReplay] Chỉ hỗ trợ dữ liệu thật: thêm --real-data (ADR-033: không kiểm định trên dữ liệu tổng hợp).")
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    universe = default_replay_universe()
    print(f"[GateReplay] Tải OHLCV thật Entrade cho {len(universe)} mã từ {args.start}...")
    dates, bars, vni = load_real_daily_bars(universe, args.start)
    print(f"[GateReplay] Đã tải {len(bars)} mã, {len(dates)} phiên ({dates[0]} -> {dates[-1]}). Dựng bảng point-in-time...")
    panel = build_replay_panel(dates, bars, vni, progress=True)
    if args.compare_time_stop:
        ts_rows = []
        for label, per in PERIODS:
            for ts in (LEGACY_ADR024_POLICY, REGIME_ADR036_POLICY):
                sub = resimulate_exits(panel, bars, vni, ts)
                m = evaluate_policy(sub, ADAPTIVE_ADR035_POLICY, per, period_label=label, mc_orders=args.mc_orders)
                ts_rows.append(replace(m, policy=ts.name))
        up = market_uptrend_series(vni, REGIME_ADR036_POLICY.regime_ma_sessions)
        for label, (a, b) in PERIODS:
            idx = [i for i, d in enumerate(dates) if a <= d.isoformat() < b]
            share = sum(1 for i in idx if up[i]) / max(len(idx), 1) * 100.0
            print(f"[GateReplay] {label}: VN-Index trên MA50 ở {share:.1f}% số phiên")
        print("\n[GateReplay] Time-stop ADR-024 vs ADR-036 trên tập lệnh MUA ADR-035 (danh mục 5 vị thế x 20% NAV):\n")
        print(format_time_stop_comparison(ts_rows))
        return 0
    rows = []
    for label, per in PERIODS:
        for pol in (LEGACY_ADR033_POLICY, ADAPTIVE_ADR035_POLICY):
            rows.append(evaluate_policy(panel, pol, per, period_label=label, mc_orders=args.mc_orders))
    print(f"\n[GateReplay] {len(panel)} quan sát, pool thay thế TB {len(panel) / max(len({o.day for o in panel}), 1):.1f} mã/phiên")
    print("Lưu ý: cổng phân phối/EPS/CAMEL không có lịch sử Fialda nên không replay; WATCH/phiên chỉ gồm vùng POC mềm.\n")
    print(format_comparison(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
