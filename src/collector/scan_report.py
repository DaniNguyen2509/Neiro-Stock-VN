"""Dinh dang bao cao quet (Terminal text & GitHub Markdown) — ADR-035 tieu de 2 tang, ADR-037, ADR-039.

Tach tu `fialda_scanner.py` (P3 audit 07/12/2026). Chi dinh dang, khong quyet dinh mua/ban.
`fialda_scanner` re-export toan bo ten de code cu khong phai sua import.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.risk_engine.position_sizer import calculate_retail_t25_position_size
from src.sector_engine.market_breadth import parse_market_breadth_dict

if TYPE_CHECKING:  # chi dung cho chu thich kieu, tranh import vong
    from src.collector.fialda_scanner import FialdaCandidate, FialdaScanner


def split_buy_and_watchlist_counts(candidates: List[Any]) -> Tuple[int, int]:
    """Dem so ma MUA va so ma WATCHLIST (ADR-035) de tieu de bao cao / dashboard khong goi watchlist la 'sieu co phieu'."""
    n_watch = sum(1 for c in candidates if getattr(c, "is_watchlist_only", False))
    return len(candidates) - n_watch, n_watch


def format_scan_title(candidates: List[Any]) -> str:
    """Tieu de bang Top theo 2 tang MUA / WATCHLIST."""
    n_buy, n_watch = split_buy_and_watchlist_counts(candidates)
    if n_watch == 0:
        return f"TOP {n_buy} SIÊU CỔ PHIẾU BẮT TẠI CHÂN SÓNG (1 THÁNG)"
    if n_buy == 0:
        return f"KHÔNG CÓ MÃ ĐỦ CHUẨN MUA — {n_watch} MÃ WATCHLIST QUAN SÁT (CHƯA CÓ QUYỀN MUA)"
    return f"TOP {n_buy} SIÊU CỔ PHIẾU + {n_watch} MÃ WATCHLIST QUAN SÁT (1 THÁNG)"


def format_top_5_report(candidates: List[FialdaCandidate], breadth: Optional[Dict[str, Any]] = None) -> str:
    """Xuat ban bao cao Top 5 Sieu Co Phieu 1 Thang dinh dang Terminal / Markdown."""
    adv = breadth.get("advances", "N/A") if breadth else "N/A"
    dec = breadth.get("declines", "N/A") if breadth else "N/A"
    pe = breadth.get("pe", "N/A") if breadth else "N/A"
    val = f"{(breadth.get('totalValue') or 0)/1e9:,.0f} ty" if breadth and breadth.get("totalValue") else "N/A"

    lines = [
        "=" * 108,
        f"   NEIRO-STOCK-VN | BÁO CÁO {format_scan_title(candidates)}   ",
        "=" * 108,
        f" [Trạng thái Thị trường] VN-Index: Tăng {adv} / Giảm {dec} | GTGD: {val} | P/E: {pe:.2f}" if isinstance(pe, (int, float)) else f" [Trạng thái Thị trường] VN-Index: Tăng {adv} / Giảm {dec} | GTGD: {val}",
        "-" * 108,
        f"{'STT':<4} {'MÃ':<6} {'TÍN HIỆU':<16} {'GIÁ HT':<8} {'VÙNG MUA':<14} {'ADTV20':<10} {'ĐIỂM TK':<8} {'SỨC CHỨA QUỸ':<12} {'TRƯỢT LẺ':<8} {'RRG(r/m)':<10} {'ĐIỂM':<6}",
        "-" * 108,
    ]

    for idx, c in enumerate(candidates, 1):
        vung_mua = f"{c.entry_low:.1f}-{c.entry_high:.1f}"
        rrg_str = f"{c.rrg_r:.0f}/{c.rrg_m:.0f}"
        adtv_str = f"{c.adtv20_billion:.1f}t"
        lines.append(
            f"{idx:<4} {c.symbol:<6} {c.signal_type:<16} {c.price:<8.1f} {vung_mua:<14} {adtv_str:<10} {c.liquidity_score:<8.0f} {c.max_shares_capacity:<12,d} {c.slippage_est_pct:<8.2f} {rrg_str:<10} {c.ranking_score:<6.1f}"
        )

    lines.extend([
        "-" * 108,
        " CHI TIẾT CHIẾN LƯỢC, THANH KHOẢN, RỦI RO T+2.5 & CATALYST:",
    ])
    for idx, c in enumerate(candidates, 1):
        rr_str = f"1:{c.rr_ratio:.1f}"
        fomo_b = getattr(c, "anti_fomo_badge", "🟢 VÙNG MUA CHUẨN")
        lot_note = getattr(c, "retail_lot_note", "")
        if not lot_note:
            lot_note = calculate_retail_t25_position_size(100_000_000.0, c.price, c.stop_loss, 0.0, symbol=c.symbol).lot_warning
        lines.append(
            f" {idx}. {c.symbol} ({c.rank_change_badge}) [{fomo_b}]: Vùng gom {c.entry_low:.2f} - {c.entry_high:.2f} | "
            f"SL {c.stop_loss:.2f} | TP1 {c.tp1:.2f} | TP2 {c.tp2:.2f} (R:R {rr_str}) | {c.t25_status_badge}\n"
            f"    -> Động lực: {c.catalyst} | Ngoại ròng: {c.foreign_net_value_billion:+.1f} tỷ\n"
            f"    -> Sức chứa thanh khoản: ADTV20 {c.adtv20_billion:.1f} tỷ (Điểm TK: {c.liquidity_score:.0f}/100) | Sức chứa quỹ (10% ADV20): {c.max_shares_capacity:,.0f} cp | Trượt giá lệnh nhỏ lẻ ({c.retail_order_shares:,d} cp): ~{c.slippage_est_pct:.2f}%\n"
            f"    -> Quản trị Nhỏ lẻ T+2.5 (Cold-Start 0% T+0): Tối đa <= 20% NAV/mã, 0% Margin, ưu tiên đặt lệnh sau 13:45. {lot_note}"
        )
    lines.append("=" * 108)
    return "\n".join(lines)


def format_top_5_markdown(
    candidates: List[FialdaCandidate],
    breadth: Optional[Dict[str, Any]] = None,
    fund_data: Optional[List[Dict[str, Any]]] = None,
    scanner: Optional["FialdaScanner"] = None,
    bank_data: Optional[List[Any]] = None,
    track_record_notice: Optional[str] = None,
) -> str:
    """Xuat ban bao cao Top N va Dinh luong co ban dinh dang GitHub Markdown cho GitHub Actions Summary / Web."""
    adv = breadth.get("advances", "N/A") if breadth else "N/A"
    dec = breadth.get("declines", "N/A") if breadth else "N/A"
    pe = f"{breadth.get('pe'):.2f}" if breadth and isinstance(breadth.get("pe"), (int, float)) else "N/A"
    val = f"{(breadth.get('totalValue') or 0)/1e9:,.0f} tỷ VND" if breadth and breadth.get("totalValue") else "N/A"
    breadth_snap = parse_market_breadth_dict(breadth)

    md = [
        f"## 🚀 NEIRO-STOCK-VN | BÁO CÁO {format_scan_title(candidates)}",
        f"> **Trạng thái Thị trường:** VN-Index Tăng **{adv}** / Giảm **{dec}** (Độ rộng A/D: **{breadth_snap.breadth_pct:.1f}%**) | Giá trị GD: **{val}** | P/E: **{pe}**",
    ]
    if track_record_notice:
        md.append(f"> {track_record_notice}")  # P0-3 (ADR-039): hieu qua thuc te tu so cai
    n_buy_md, n_watch_md = split_buy_and_watchlist_counts(candidates)
    if n_watch_md:
        md.append(
            f"> ⛔ **Watchlist (ADR-035):** {n_watch_md} mã chỉ để theo dõi (vướng cổng phân phối hoặc vị trí so với nền POC) — "
            "KHÔNG có quyền mua mới và KHÔNG ghi vào sổ cái tín hiệu. Lý do ghi ở cột Tín Hiệu AI."
        )
    if breadth_snap.warning_banner:
        md.append(f"> {breadth_snap.warning_banner}")
    if scanner and scanner.token:
        md.append("> 🟢 **Trạng Thái Dữ Liệu:** `REAL-TIME FIALDA PRO API` (Dữ liệu khớp lệnh trực tiếp từ sàn)")
    else:
        md.append("> 🟡 **Trạng Thái Dữ Liệu:** `BẢNG GIÁ REAL-TIME THỰC TẾ (ENTRADE/DNSE PUBLIC)` | Chiến thuật định lượng mô phỏng")
    md.extend([
        "",
        "| STT | Mã CP | Tín Hiệu AI | Giá HT | Vùng Mua | Cắt Lỗ | Chốt Lời (TP1 / TP2) | Thanh Khoản | Chuẩn Quỹ | RRG | Điểm IBD | Tích Luỹ | Ngoại Ròng | Điểm AI | Kỳ Trước |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])

    for idx, c in enumerate(candidates, 1):
        base_sig = "`CHÂN SÓNG`" if "CHO_MUA" in c.signal_type else "`ĐỘT BIẾN GT`"
        fomo_b = getattr(c, "anti_fomo_badge", "🟢 VÙNG MUA CHUẨN")
        buy_perm = getattr(c, "buy_permission", "BUY_OK")
        sig = f"{base_sig} {fomo_b}" if buy_perm != "BUY_OK" else base_sig
        fn = f"{c.foreign_net_value_billion:+.1f} tỷ"
        ad_letter = getattr(c, "acc_diss_rating", "C")
        liq_tag = "`SIÊU TK`" if c.liquidity_score >= 90 else ("`CHUẨN QUỸ`" if c.liquidity_score >= 75 else "`ĐẠT BIÊN`")
        if getattr(c, "prev_rank", None) is not None:
            delta = getattr(c, "rank_change_delta", None)
            if delta is not None and delta > 0:
                prev_str = f"#{c.prev_rank} (+{delta})"
            elif delta is not None and delta < 0:
                prev_str = f"#{c.prev_rank} ({delta})"
            else:
                prev_str = f"#{c.prev_rank} (=)"
        else:
            prev_str = "Mới"

        md.append(
            f"| **{idx}** | **{c.symbol}** | {sig} | **{c.price:.2f}** | `{c.entry_low:.2f} - {c.entry_high:.2f}` | **{c.stop_loss:.2f}** | **{c.tp1:.2f}** / **{c.tp2:.2f}** | **{c.adtv20_billion:.1f}t** | {liq_tag} | {c.rrg_r:.0f}/{c.rrg_m:.0f} | **{c.composite_rating}** | `{ad_letter}` | {fn} | **{c.ranking_score:.1f}** | {prev_str} |"
        )

    md.extend([
        "",
        "### 🎯 Kế Hoạch Tác Chiến, Điểm Thoát Lệnh T+2.5 & Catalysts:",
    ])
    for idx, c in enumerate(candidates, 1):
        flow_b = getattr(c, "flow_badge", "🟢 NỘI GOM CÂN HÀNG")
        prop_v = getattr(c, "prop_net_value_billion", 0.0)
        has_prop = getattr(c, "has_actual_prop_flow", False)
        prop_desc = f"Tự doanh thực tế: {prop_v:+.1f} tỷ" if has_prop else "Tự doanh: Chưa công bố EOD (N/A)"
        fomo_b = getattr(c, "anti_fomo_badge", "🟢 VÙNG MUA CHUẨN")
        lot_note = getattr(c, "retail_lot_note", "")
        if not lot_note:
            lot_note = calculate_retail_t25_position_size(100_000_000.0, c.price, c.stop_loss, 0.0, symbol=c.symbol).lot_warning
        md.extend([
            f"- **{c.symbol} ({c.price:.2f})** `{c.rank_change_badge}` | **{fomo_b}**: Vùng gom T0 `{c.entry_low:.2f} - {c.entry_high:.2f}` | Cắt lỗ cấu trúc: `{c.stop_loss:.2f}` | TP1 (Net 1.5R): `{c.tp1:.2f}` | TP2 (Net 2.5R): `{c.tp2:.2f}` (R:R `1:{c.rr_ratio:.1f}`)",
            f"  - *Ma trận Dòng tiền:* {flow_b} (Khối ngoại: {c.foreign_net_value_billion:+.1f} tỷ | {prop_desc})",
            f"  - *Động lực:* {c.catalyst}",
            f"  - *Sức chứa Quỹ & Lô 100 HOSE:* ADTV20 `{c.adtv20_billion:.1f} tỷ` (Điểm TK: `{c.liquidity_score:.0f}/100`) | Sức chứa quỹ (10% ADV20): `{c.max_shares_capacity:,.0f} cp` | Trượt giá lệnh nhỏ lẻ (`{c.retail_order_shares:,d} cp`): ~`{c.slippage_est_pct:.2f}%`. {lot_note}",
            f"  - *Quản trị Nhỏ lẻ T+2.5 (Cold-Start 0% T+0):* Trạng thái `{c.t25_status_badge}`. Tài khoản chưa có sẵn hàng T+0 chỉ giải ngân tối đa **<= 20% NAV/mã**, **0% Margin**, ưu tiên đặt lệnh sau **13:45** để tránh bẫy kéo xả phiên sáng.",
        ])

    # Bo sung Bang Xep Hang Dinh Luong Co Ban (Piotroski F-Score & P/E) that tu Fialda
    if fund_data:
        md.extend([
            "",
            "### 📊 BẢNG XẾP HẠNG ĐỊNH LƯỢNG CƠ BẢN (PIOTROSKI F-SCORE & P/E)",
            "> *Nguồn: Báo cáo tài chính chuẩn hóa & Bảng giá Real-time Fialda VIP*",
            "",
            "| Mã CP | Tên Doanh Nghiệp | Nhóm Ngành | Giá Khớp (1,000 đ) | F-Score | P/E | P/B | CFO / NI | Xếp Hạng |",
            "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        for s in fund_data:
            rank_badge = "`ĐỊNH CHẾ GOM`" if s.get("is_institutional") else "`THEO DÕI`"
            f_score_val = s.get("f_score_str", "N/A")
            md.append(
                f"| **{s['symbol']}** | {s['company_name']} | {s['sector']} | **{s['price']:.2f}** | **{f_score_val}** | {s['pe']:.1f} | {s['pb']:.1f} | {s['cfo_ni']:.2f} | {rank_badge} |"
            )
        md.extend([
            "",
            "> 💡 **Ghi chú định lượng học thuật (Piotroski, 2000):** Thang điểm *Piotroski F-Score (0-9)* loại trừ các Ngân hàng thương mại (MBB, VCB) do đặc thù BCTC ngành ngân hàng không có *Giá vốn/Biên Lợi Nhuận Gộp* và *Hệ số Thanh toán ngắn hạn (Current Ratio)*. Xem bảng định lượng CAMEL & Basel II/III chi tiết bên dưới.",
        ])

    # Bo sung Bang Dinh Luong Ngan Hang Thuong Mai (CAMEL & Basel II/III)
    if bank_data:
        md.extend([
            "",
            "### 🏦 BẢNG ĐỊNH LƯỢNG NGÂN HÀNG THƯƠNG MẠI (CAMEL & BASEL II/III QUANT)",
            "> *Khung định lượng độc quyền theo Thông tư 41/2016/TT-NHNN & Chuẩn quốc tế Basel II/III*",
            "",
            "| Mã CP | Tên Ngân Hàng | Giá Khớp | Điểm CAMEL | CASA (%) | NIM (%) | NPL Nợ Xấu | LLR Bao Phủ | CIR (%) | ROE (%) | P/B | Xếp Hạng CAMEL |",
            "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        for b in bank_data:
            m = b.metrics
            md.append(
                f"| **{b.symbol}** | {b.bank_name} | **{b.price:.2f}** | **{b.total_score:.0f}/100** | **{m.casa:.1f}%** | {m.nim:.1f}% | {m.npl:.2f}% | **{m.llr:.0f}%** | {m.cir:.1f}% | {m.roe:.1f}% | **{m.pb:.1f}** | `{b.tier}` |"
            )

    # Bo sung Bao cao Tai chinh 4 quy gan nhat (BCTC) - Thong ke 1 CP / 1 dong duy nhat
    if scanner and candidates:
        spotlight = [c.symbol for c in candidates[:5]]
        md.extend([
            "",
            "### 📑 BÁO CÁO KẾT QUẢ KINH DOANH CÁC QUÝ GẦN NHẤT (DOANH THU & LỢI NHUẬN RÒNG BCTC)",
            "> *Thống kê xu hướng tăng trưởng 1 CP / 1 dòng duy nhất • Nguồn: Báo cáo tài chính Fialda VIP API*",
            "",
            "| Mã CP | Kỳ BCTC | DTT Quý N-2 | DTT Quý N-1 | DTT Quý N (Mới) | LNST Quý N-2 | LNST Quý N-1 | LNST Quý N (Mới) | Tăng Trưởng QoQ | Biên Gộp | Xu Hướng Động Lượng |",
            "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        for sym in spotlight:
            try:
                quarters = scanner.get_income_statement(sym, is_quarter=True)
            except Exception:
                quarters = []
            if not quarters:
                continue
            q_latest = quarters[0]
            q_name = f"Q{q_latest.get('quarter')}/{q_latest.get('year')}"
            rev0 = q_latest.get("revenue_billion", 0.0)
            gp0 = q_latest.get("gross_profit_billion", 0.0)
            np0 = q_latest.get("net_profit_billion", 0.0)
            margin0 = round((gp0 / rev0 * 100.0), 1) if rev0 > 0 else 0.0

            rev1 = quarters[1].get("revenue_billion", 0.0) if len(quarters) > 1 else 0.0
            np1 = quarters[1].get("net_profit_billion", 0.0) if len(quarters) > 1 else 0.0

            rev2 = quarters[2].get("revenue_billion", 0.0) if len(quarters) > 2 else 0.0
            np2 = quarters[2].get("net_profit_billion", 0.0) if len(quarters) > 2 else 0.0

            if len(quarters) > 1 and np1 != 0:
                growth_qoq = round(((np0 - np1) / abs(np1)) * 100.0, 1)
                growth_str = f"{growth_qoq:+.1f}%"
            else:
                growth_qoq = 0.0
                growth_str = "N/A"

            if len(quarters) >= 3 and np0 > np1 > np2 and np0 > 0:
                eval_tag = "🚀 TĂNG TỐC 3 QUÝ"
            elif growth_qoq >= 50.0:
                eval_tag = "🔥 BÙNG NỔ LNST"
            elif growth_qoq > 0:
                eval_tag = "↗ TĂNG TRƯỞNG DƯƠNG"
            elif np0 < 0:
                eval_tag = "⚠️ LỖ RÒNG"
            else:
                eval_tag = "↘ CHẬM LẠI"

            growth_badge = f"`{growth_str}` ↗" if growth_qoq > 0 else f"`{growth_str}`"
            md.append(
                f"| **{sym}** | `{q_name}` | {rev2:,.1f} tỷ | {rev1:,.1f} tỷ | **{rev0:,.1f} tỷ** | {np2:,.1f} tỷ | {np1:,.1f} tỷ | **{np0:,.1f} tỷ** | {growth_badge} | {margin0:.1f}% | `{eval_tag}` |"
            )

        # Bo sung Tin tuc & Su kien doanh nghiep
        md.extend([
            "",
            "### 📰 TIN TỨC DOANH NGHIỆP & LỊCH SỰ KIỆN MỚI NHẤT (SPOTLIGHT)",
            "> *Nguồn: Cổng công bố thông tin Fialda Real-time*",
            "",
        ])
        events_rendered = 0
        for sym in spotlight[:4]:
            try:
                news_list = scanner.get_company_news(sym, page_size=1)
            except Exception:
                news_list = []
            try:
                events_list = scanner.get_company_events(sym)
            except Exception:
                events_list = []

            for n in news_list:
                md.append(f"- **[{n['symbol']}] {n['title']}** ({n['time']} • *{n['source']}*)")
                if n.get("short_content") and n["short_content"].strip() != n["title"].strip():
                    md.append(f"  > {n['short_content']}")
            for ev in events_list[:1]:
                events_rendered += 1
                md.append(f"- 📅 **[{ev['symbol']} - SỰ KIỆN]** Ngày: `{ev['date']}` — *{ev['event_name']}*")
        if events_rendered == 0:
            md.append("- 📅 *Chưa ghi nhận lịch chốt quyền / ĐHCĐ mới từ cổng CBTT Fialda cho nhóm Spotlight.*")

    md.extend([
        "",
        "---",
        "*Báo cáo được tạo tự động bởi Neiro-Stock-VN Fialda VIP Expert Harvester trên GitHub Actions.*"
    ])
    return "\n".join(md)
