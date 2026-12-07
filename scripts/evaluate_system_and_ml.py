"""Script Đánh Giá Toàn Diện Hệ Thống & Thẩm Định Dữ Liệu Machine Learning (ADR-022).

Chạy quy trình kiểm toán 3 tầng độc lập:
1. Đánh giá Định lượng Quy tắc: Walk-Forward Backtesting Engine (mặc định trên dữ liệu benchmark TỔNG HỢP — báo cáo ghi rõ nguồn).
2. Đánh giá Hiệu suất Thực tế: Sổ cái tín hiệu Live (Active Signals & Realized Outcomes, PnL T+2.5/T+5/T+10).
3. Thẩm định Dữ liệu Machine Learning: Sample Size, Schema Drift, Class Imbalance, Feature Completeness.

Xuất báo cáo tổng hợp tự động ra reports/system_and_ml_evaluation.md.
"""

from datetime import datetime, timezone, timedelta
import logging
from pathlib import Path
import sys
from typing import Optional
import pandas as pd

# Thiết lập đường dẫn root
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.backtesting.walk_forward import WalkForwardCoordinator  # noqa: E402 (sau khi them REPO_ROOT vao sys.path)
from src.ml.dataset_validator import MLDatasetValidator  # noqa: E402

logger = logging.getLogger(__name__)
VN_TZ = timezone(timedelta(hours=7))


def run_comprehensive_evaluation(
    output_path: Optional[Path] = None,
    dataset_path: Optional[Path] = None,
) -> str:
    """Thực thi đánh giá toàn diện hệ thống và xuất báo cáo Markdown."""
    now_vn = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")
    out_file = output_path or (REPO_ROOT / "reports" / "system_and_ml_evaluation.md")
    data_file = dataset_path or (REPO_ROOT / "data" / "ml_signals_dataset.csv")

    # 1. ĐÁNH GIÁ ĐỊNH LƯỢNG HỆ THỐNG (WALK-FORWARD BACKTESTING 2021 - 2026)
    coordinator = WalkForwardCoordinator()
    wf_res = coordinator.run_full_walk_forward()
    r_is = wf_res["in_sample"]
    r_oos = wf_res["out_of_sample"]
    r_full = wf_res["full"]
    is_synthetic = wf_res.get("data_source") == "SYNTHETIC_BENCHMARK"
    wf_bars = wf_res.get("total_bars", 0)
    if is_synthetic:
        quant_verdict = "**⚪ CHƯA KIỂM ĐỊNH TRÊN GIÁ THẬT**"
        quant_data_note = f"{wf_bars:,} phiên **dữ liệu tổng hợp (synthetic)**"
        quant_decision = "Kết quả chỉ để kiểm tra engine chạy đúng luật T+2.5, **không** chứng minh hiệu quả trên thị trường thật"
        wf_data_banner = (
            "> ⚠️ **CẢNH BÁO: Bảng dưới chạy trên dữ liệu benchmark TỔNG HỢP (sinh ngẫu nhiên có seed), không phải lịch sử giá thật.** "
            "Các con số chỉ xác nhận engine mô phỏng đúng luật T+2.5 và phí/thuế; không dùng để đánh giá lợi nhuận kỳ vọng. "
            "Chạy `python -m src.backtesting.walk_forward --real-data` để kiểm định trên dữ liệu Entrade thật."
        )
    else:
        quant_verdict = "**🔵 ĐÃ KIỂM ĐỊNH TRÊN DỮ LIỆU ĐƯỢC CUNG CẤP**"
        quant_data_note = f"{wf_bars:,} phiên dữ liệu được cung cấp"
        quant_decision = f"Sharpe OOS = **{r_oos.sharpe_ratio:.2f}**, MDD = **{r_oos.max_drawdown_pct:.2f}%**"
        wf_data_banner = "*Mô phỏng chu kỳ thanh toán T+2.5 và phí thuế thực tế trên dữ liệu được cung cấp.*"

    # 2. ĐÁNH GIÁ SỔ CÁI TÍN HIỆU THỰC TẾ (LIVE TRACK RECORD)
    live_df = pd.DataFrame()
    if data_file.exists():
        try:
            live_df = pd.read_csv(data_file)
        except Exception as e:
            logger.warning(f"Không thể đọc {data_file}: {e}")

    total_live = len(live_df)
    closed_live = 0
    active_live = 0
    live_wr = 0.0
    mean_pnl = 0.0
    mean_mfe = 0.0
    mean_mae = 0.0
    closed_pnl_mean = 0.0
    stop_loss_cnt = 0
    tp1_cnt = 0
    tp2_cnt = 0

    if total_live > 0:
        if "is_closed" in live_df.columns:
            closed_mask = live_df["is_closed"] == True  # noqa: E712 (mask pandas, giu ngu nghia voi cot object/NaN)
            closed_live = int(closed_mask.sum())
            active_live = total_live - closed_live

            if closed_live > 0 and "pnl_pct" in live_df.columns:
                closed_pnl_mean = round(float(live_df.loc[closed_mask, "pnl_pct"].mean()), 2)

        if "outcome_label" in live_df.columns:
            stop_loss_cnt = int((live_df["outcome_label"] == "STOP_LOSS").sum())
            tp1_cnt = int((live_df["outcome_label"] == "WIN_TP1").sum())
            tp2_cnt = int((live_df["outcome_label"] == "WIN_TP2").sum())
            if closed_live > 0:
                live_wr = round(((tp1_cnt + tp2_cnt) / closed_live) * 100.0, 2)

        if "pnl_pct" in live_df.columns:
            mean_pnl = round(float(live_df["pnl_pct"].mean()), 2)
        if "mfe_pct" in live_df.columns:
            mean_mfe = round(float(live_df["mfe_pct"].mean()), 2)
        if "mae_pct" in live_df.columns:
            mean_mae = round(float(live_df["mae_pct"].mean()), 2)

    # 3. THẨM ĐỊNH DỮ LIỆU MACHINE LEARNING
    validator = MLDatasetValidator()
    audit = validator.audit_dataset(live_df)

    # 4. TỔNG HỢP NỘI DUNG BÁO CÁO MARKDOWN
    report = rf"""# 📊 Báo Cáo Đánh Giá Toàn Diện Hệ Thống & Machine Learning
*Hệ thống Neiro-Stock-VN • Thời điểm lập báo cáo: `{now_vn}` (Giờ VN UTC+7)*

---

## 📌 Tóm Tắt Định Hướng (Executive Verdict)

| Hạng Mục | Kết Luận Thẩm Định | Tình Trạng Dữ Liệu | Quyết Nghị Triển Khai |
| :--- | :---: | :---: | :--- |
| **Hệ Thống Định Lượng (Rule-Based Quant)** | {quant_verdict} | {quant_data_note} | {quant_decision} |
| **Sổ Cái Tín Hiệu Live (Live Signals)** | **🟡 THEO DÕI** | {total_live} vị thế ({closed_live} đóng, {active_live} mở) | Win Rate lệnh đã đóng = **{live_wr}%**, PnL TB lệnh đóng = **{closed_pnl_mean:+.2f}%** |
| **Mô Hình Machine Learning (ML Models)** | **🔴 CHƯA ĐỦ ĐIỀU KIỆN HUẤN LUYỆN** | {audit['total_samples']} mẫu (thiếu {audit['minimum_sample_gap']} mẫu) | Sử dụng làm Pilot Cold-Start, tiếp tục tích lũy dữ liệu tự động |

---

## 1. Báo Cáo Kiểm Định Walk-Forward Backtesting (2021 - 2026)
{wf_data_banner}

| Chỉ Số Đánh Giá | In-Sample (2021 - 2023) | Out-of-Sample (2024 - 2026) | Toàn Kỳ (2021 - 2026) | Ghi Chú Ý Nghĩa |
| :--- | :---: | :---: | :---: | :--- |
| **Tổng Lợi Nhuận (Total Return)** | **{r_is.total_return_pct:+.2f}%** | **{r_oos.total_return_pct:+.2f}%** | **{r_full.total_return_pct:+.2f}%** | |
| **Tỷ Suất Sinh Lời Hàng Năm (CAGR)** | {r_is.cagr_pct:.2f}% | **{r_oos.cagr_pct:.2f}%** | {r_full.cagr_pct:.2f}% | |
| **Sharpe Ratio (Rf = 4.5%)** | {r_is.sharpe_ratio:.2f} | **{r_oos.sharpe_ratio:.2f}** | {r_full.sharpe_ratio:.2f} | |
| **Sortino Ratio** | {r_is.sortino_ratio:.2f} | **{r_oos.sortino_ratio:.2f}** | {r_full.sortino_ratio:.2f} | |
| **Sụt Giảm Tối Đa (Max Drawdown)** | {r_is.max_drawdown_pct:.2f}% | **{r_oos.max_drawdown_pct:.2f}%** | {r_full.max_drawdown_pct:.2f}% | |
| **Tỷ Lệ Thắng (Win Rate %)** | {r_is.win_rate_pct:.2f}% | **{r_oos.win_rate_pct:.2f}%** | {r_full.win_rate_pct:.2f}% | Khớp lệnh theo T+2.5 |
| **Profit Factor (Lãi gộp / Lỗ gộp)** | {r_is.profit_factor:.2f} | **{r_oos.profit_factor:.2f}** | {r_full.profit_factor:.2f} | |
| **Alpha vs VN-Index** | **{r_is.alpha_pct:+.2f}%** | {r_oos.alpha_pct:+.2f}% | {r_full.alpha_pct:+.2f}% | |
| **Lần Chặn Bán Ép T+2.5** | {r_is.t25_blocked_count} | {r_oos.t25_blocked_count} | {r_full.t25_blocked_count} | Đảm bảo đúng luật thanh toán VN |
| **Số Lượng Giao Dịch** | {r_is.total_trades} | {r_oos.total_trades} | {r_full.total_trades} | Tần suất giao dịch chọn lọc |

---

## 2. Báo Cáo Phân Tích Sổ Cái Tín Hiệu Thực Tế (Live Track Record)
*Dữ liệu ghi nhận trực tiếp từ Fialda VIP qua pipeline quét tự động (tệp `data/ml_signals_dataset.csv`).*

- **Tổng số vị thế theo dõi:** **{total_live}** mã cổ phiếu.
- **Trạng thái vòng đời vị thế:**
  - **Đã đóng (Closed):** **{closed_live}** mã ({stop_loss_cnt} STOP_LOSS, {tp1_cnt} WIN_TP1, {tp2_cnt} WIN_TP2). Win Rate: **{live_wr}%**, PnL trung bình đóng: **{closed_pnl_mean:+.2f}%**.
  - **Đang mở (Active):** **{active_live}** mã.
- **Thống kê biên độ dịch chuyển giá:**
  - **PnL lũy kế trung bình:** **{mean_pnl:+.2f}%**.
  - **Lợi nhuận tiềm năng cực đại (Mean MFE):** **{mean_mfe:+.2f}%**.
  - **Sụt giảm cực đại trung bình (Mean MAE):** **{mean_mae:+.2f}%**.
- *Ghi chú: Nhãn của các lệnh đóng trước ADR-032 (07/12/2026) giữ nguyên theo quy tắc cũ (thắng khi MFE ≥ 5%), chưa được gán lại.*

---

## 3. Thẩm Định Dữ Liệu Machine Learning & Lộ Trình Chuẩn Hóa
*Đối chiếu với Bộ Tiêu Chuẩn Thống Kê Tabular Machine Learning (ADR-011 / ADR-019 / ADR-022).*

| Tiêu Chí Kỹ Thuật | Hiện Trạng Dữ Liệu | Tiêu Chuẩn Sản Xuất | Đánh Giá Rủi Ro |
| :--- | :---: | :---: | :--- |
| **Quy mô mẫu (Sample Size)** | **{audit['total_samples']}** dòng | $\ge {audit['minimum_sample_gap'] + audit['total_samples']}$ dòng | 🔴 Cực kỳ thiếu mẫu (dễ Overfitting) |
| **Mẫu chuẩn hóa v2** | **{audit['v2_count']}** ({audit['v2_ratio_pct']}%) | 100% mẫu chuẩn v2 | ⚠️ {audit['v1_legacy_count']} mẫu cũ v1_legacy thiếu đặc trưng T0 |
| **Mất cân bằng nhãn (Imbalance)** | **{audit['imbalance_ratio']}:1**  | $\le 4:1$ | 🔴 Bẫy Dummy Guessing (cần Class Weights) |
| **Độ hoàn thiện đặc trưng v2** | **{audit['v2_feature_completeness_pct']}%** | $\ge 80.0\%$ | ⚠️ Các trường PE, PB, CAMEL, Basis đang khuyết ở v1 |

### 🛠️ Lộ Trình Chuẩn Hóa Đã Triển Khai (ADR-022):
1. **Module Tiền Xử Lý (`src.ml.preprocessor.MLSignalPreprocessor`):**
   - Hỗ trợ `clean_and_filter_schema(drop_legacy=True)` loại bỏ hoàn toàn nhiễu từ các mẫu v1_legacy.
   - Chuẩn hóa phân vị **Winsorization (1% – 99%)** khử nhiễu ngoại lai tài chính.
   - Chuẩn hóa **Robust Scaling** theo Median/IQR chống méo lệch dữ liệu.
   - Tính toán **Class Weights** bù trừ mất cân bằng nhãn.
   - Phân chia **Purged Time-Series Split** có khoảng đệm 3 phiên chống rò rỉ dữ liệu T+2.5.
2. **Khuyến Nghị Vận Hành:**
   - **Hiện tại:** Duy trì chạy pipeline quét tự động 30 phút/lần trên GitHub Actions để tích lũy hữu cơ các mẫu schema `v2`.
   - **Khi đạt $\ge 500$ mẫu v2:** Xuất dữ liệu sang Google Colab để train LightGBM / XGBoost theo hướng dẫn tại `docs/google_sheets_setup.md` mà không cài đặt gói nặng lên máy local (bảo tồn Zero-Waste Mandate).
"""

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    print("Đang thực thi đánh giá toàn diện Hệ thống & Machine Learning...")
    report_text = run_comprehensive_evaluation()
    print("Hoàn tất! Báo cáo đã được lưu tại reports/system_and_ml_evaluation.md.")
    print("-" * 60)
    for line in report_text.splitlines()[:35]:
        print(line)
    print("...\n[Xem đầy đủ báo cáo tại reports/system_and_ml_evaluation.md]")
