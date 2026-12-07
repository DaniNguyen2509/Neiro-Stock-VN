# 📊 Báo Cáo Đánh Giá Toàn Diện Hệ Thống & Machine Learning
*Hệ thống Neiro-Stock-VN • Thời điểm lập báo cáo: `2026-12-07 10:55:59` (Giờ VN UTC+7)*

---

## 📌 Tóm Tắt Định Hướng (Executive Verdict)

| Hạng Mục | Kết Luận Thẩm Định | Tình Trạng Dữ Liệu | Quyết Nghị Triển Khai |
| :--- | :---: | :---: | :--- |
| **Hệ Thống Định Lượng (Rule-Based Quant)** | **⚪ CHƯA KIỂM ĐỊNH TRÊN GIÁ THẬT** | 1,450 phiên **dữ liệu tổng hợp (synthetic)** | Kết quả chỉ để kiểm tra engine chạy đúng luật T+2.5, **không** chứng minh hiệu quả trên thị trường thật |
| **Sổ Cái Tín Hiệu Live (Live Signals)** | **🟡 THEO DÕI** | 103 vị thế (98 đóng, 5 mở) | Win Rate lệnh đã đóng = **5.1%**, PnL TB lệnh đóng = **-2.07%** |
| **Mô Hình Machine Learning (ML Models)** | **🔴 CHƯA ĐỦ ĐIỀU KIỆN HUẤN LUYỆN** | 103 mẫu (thiếu 397 mẫu) | Sử dụng làm Pilot Cold-Start, tiếp tục tích lũy dữ liệu tự động |

---

## 1. Báo Cáo Kiểm Định Walk-Forward Backtesting (2021 - 2026)
> ⚠️ **CẢNH BÁO: Bảng dưới chạy trên dữ liệu benchmark TỔNG HỢP (sinh ngẫu nhiên có seed), không phải lịch sử giá thật.** Các con số chỉ xác nhận engine mô phỏng đúng luật T+2.5 và phí/thuế; không dùng để đánh giá lợi nhuận kỳ vọng. Chạy `python -m src.backtesting.walk_forward --real-data` để kiểm định trên dữ liệu Entrade thật.

| Chỉ Số Đánh Giá | In-Sample (2021 - 2023) | Out-of-Sample (2024 - 2026) | Toàn Kỳ (2021 - 2026) | Ghi Chú Ý Nghĩa |
| :--- | :---: | :---: | :---: | :--- |
| **Tổng Lợi Nhuận (Total Return)** | **-3.08%** | **+15.72%** | **+12.64%** | |
| **Tỷ Suất Sinh Lời Hàng Năm (CAGR)** | -1.01% | **5.64%** | 2.09% | |
| **Sharpe Ratio (Rf = 4.5%)** | -1.06 | **0.26** | -0.49 | |
| **Sortino Ratio** | -1.38 | **0.41** | -0.68 | |
| **Sụt Giảm Tối Đa (Max Drawdown)** | 9.78% | **3.71%** | 9.78% | |
| **Tỷ Lệ Thắng (Win Rate %)** | 40.82% | **58.97%** | 48.86% | Khớp lệnh theo T+2.5 |
| **Profit Factor (Lãi gộp / Lỗ gộp)** | 0.86 | **2.45** | 1.38 | |
| **Alpha vs VN-Index** | **+3.85%** | -149.62% | -135.84% | |
| **Lần Chặn Bán Ép T+2.5** | 4 | 1 | 5 | Đảm bảo đúng luật thanh toán VN |
| **Số Lượng Giao Dịch** | 49 | 39 | 88 | Tần suất giao dịch chọn lọc |

---

## 2. Báo Cáo Phân Tích Sổ Cái Tín Hiệu Thực Tế (Live Track Record)
*Dữ liệu ghi nhận trực tiếp từ Fialda VIP qua pipeline quét tự động (tệp `data/ml_signals_dataset.csv`).*

- **Tổng số vị thế theo dõi:** **103** mã cổ phiếu.
- **Trạng thái vòng đời vị thế:**
  - **Đã đóng (Closed):** **98** mã (70 STOP_LOSS, 3 WIN_TP1, 2 WIN_TP2). Win Rate: **5.1%**, PnL trung bình đóng: **-2.07%**.
  - **Đang mở (Active):** **5** mã.
- **Thống kê biên độ dịch chuyển giá:**
  - **PnL lũy kế trung bình:** **-1.96%**.
  - **Lợi nhuận tiềm năng cực đại (Mean MFE):** **+1.34%**.
  - **Sụt giảm cực đại trung bình (Mean MAE):** **-6.50%**.
- *Ghi chú: Nhãn của các lệnh đóng trước ADR-032 (07/12/2026) giữ nguyên theo quy tắc cũ (thắng khi MFE ≥ 5%), chưa được gán lại.*

---

## 3. Thẩm Định Dữ Liệu Machine Learning & Lộ Trình Chuẩn Hóa
*Đối chiếu với Bộ Tiêu Chuẩn Thống Kê Tabular Machine Learning (ADR-011 / ADR-019 / ADR-022).*

| Tiêu Chí Kỹ Thuật | Hiện Trạng Dữ Liệu | Tiêu Chuẩn Sản Xuất | Đánh Giá Rủi Ro |
| :--- | :---: | :---: | :--- |
| **Quy mô mẫu (Sample Size)** | **103** dòng | $\ge 500$ dòng | 🔴 Cực kỳ thiếu mẫu (dễ Overfitting) |
| **Mẫu chuẩn hóa v2** | **25** (24.27%) | 100% mẫu chuẩn v2 | ⚠️ 78 mẫu cũ v1_legacy thiếu đặc trưng T0 |
| **Mất cân bằng nhãn (Imbalance)** | **16.17:1**  | $\le 4:1$ | 🔴 Bẫy Dummy Guessing (cần Class Weights) |
| **Độ hoàn thiện đặc trưng v2** | **24.64%** | $\ge 80.0\%$ | ⚠️ Các trường PE, PB, CAMEL, Basis đang khuyết ở v1 |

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
