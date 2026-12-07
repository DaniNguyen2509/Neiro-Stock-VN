# ADR-037: Trượt giá hiển thị theo lệnh nhỏ lẻ thật (F-8)

- **Trạng thái:** Accepted (2026-12-07) — chủ dự án duyệt "ok merge", triển khai qua PR #7
- **Phạm vi:** `src/risk_engine/liquidity_sizer.py`, `src/collector/fialda_scanner.py`, `src/risk_engine/signal_tracker.py` (chú thích), `src/risk_engine/__init__.py`
- **Liên quan:**
  - Bổ sung ADR-003 (sức chứa danh mục): mô hình lệnh quỹ 10% ADV20 giữ nguyên.
  - Không đổi các quyết định sau:
    - ADR-032: cổng T+2.5 và nhãn TP1.
    - ADR-033: không thêm dữ liệu mẫu.
    - ADR-035: cổng MUA/WATCHLIST.
    - ADR-036: time-stop.
    - Xếp hạng, SL/TP.

## 1. Bối cảnh

Mục F-8 trong rà soát của chủ dự án ngày 07/12/2026 nêu vấn đề sau. Báo cáo Top in dòng "KL mua tối đa: N cp (Trượt giá: ~x%)", với số liệu lấy từ `calculate_portfolio_capacity`.

Hàm này không nhận cỡ lệnh, nên luôn đánh giá **lệnh quỹ = 10% ADV20**:

$$\text{Slippage} = 0.25 + 2.5 \times 0.10^{0.6} \approx 0.88\%$$

Kết quả là mọi mã đều ra **cùng một con số 0.88%**. Đây không phải chi phí của lệnh hệ thống khuyên nhà đầu tư cá nhân đặt:
- NAV 100 triệu, ≤ 20% NAV mỗi mã, rủi ro 1.25%;
- thường 100–2.200 cp, tức ≤ 0.2% ADV20.

Ngoài ra, giá trị hằng số này được ghi vào feature ML `slippage_est_pct_t0` nên feature không mang thông tin.

**Câu hỏi nghiên cứu:** công thức nào ước tính đúng chi phí thực thi 1 chiều của lệnh nhỏ lẻ mà hệ thống khuyến nghị?

## 2. Phương pháp (dữ liệu thật)

- **Tập mã:** `default_replay_universe()`, lọc ADTV20 ≥ 10 tỷ (từ OHLCV Entrade 20 phiên) và giá ≥ 6.000đ, còn **104 mã**: 93 HOSE, 7 HNX, 4 UPCoM.
- **Sổ lệnh thật:** VPS `getliststockdata`.
  - 3 bước giá mua và 3 bước giá bán (g1–g6). Khối lượng tính theo đơn vị 10 cp.
  - Đã đối chiếu: HPG 1.158.790 × 10 = KL Entrade 11.587.900.
  - Sàn lấy theo `marketId`.
- **Cỡ lệnh:** đúng `calculate_retail_t25_position_size(100_000_000, giá, SL = giá × 0.94)`, ra 100–2.200 cp (trung vị 900 cp).
- **Chi phí thật:** đi sổ lệnh bên bán từ bước 1 đến bước 3 để có giá khớp bình quân (VWAP), rồi tính $(VWAP / mid - 1) \times 100$.
  - Phần vượt 3 bước giá tính ở bước cuối + 1 tick. Trường hợp này chỉ xảy ra ở 1/104 mã.
- **Kết quả chi phí thật:** TB **0.178%**, trung vị **0.145%**, p90 0.297%, max 1.113%.
- **Script:** chạy ngoài repo (scratch), không ghi vào `data/`. Không thêm dữ liệu vào production.

## 3. Thang chấm 100 điểm

| Nhóm | Tiêu chí | Điểm |
| :--- | :--- | ---: |
| A. Độ chính xác (50) | MAE: 0.30 → 0.05 pp tuyến tính | 20 |
| | Tỷ lệ mã lệch ≤ ±0.10 pp: 30% → 90% | 15 |
| | \|Độ lệch TB\|: 0.20 → 0.03 pp | 5 |
| | Spearman (xếp hạng mã đắt/rẻ): 0 → 0.7 | 10 |
| B. Đúng đối tượng (20) | Dùng cỡ lệnh nhỏ lẻ thật | 10 |
| | Biết bước giá / sàn | 5 |
| | Giữ riêng sức chứa quỹ | 5 |
| C. Vận hành (15) | Không thêm API mới | 5 |
| | Kiểm chứng độc lập được | 5 |
| | Không đổi quyết định MUA / xếp hạng | 5 |
| D. Minh bạch (15) | Hiện cỡ lệnh | 5 |
| | Ghi chú đổi nghĩa feature ML | 5 |
| | Không còn con số hằng / vô nghĩa | 5 |

## 4. Phương án và kết quả (104 mã)

| Phương án | Ước tính TB | MAE (pp) | ≤ ±0.10 pp | Lệch TB | Spearman | Số giá trị khác nhau | Điểm |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| O0 hiện tại: lệnh quỹ 10% ADV20, spread 0.25% | 0.880 | 0.707 | 1% | +0.702 | 0.01 | **1** | 20.2 |
| O1 lệnh nhỏ lẻ, spread cố định 0.25% | 0.276 | 0.140 | 34% | +0.097 | 0.18 | 6 | 64.3 |
| O2 lệnh nhỏ lẻ, spread = 1 bước giá | 0.293 | 0.154 | 33% | +0.115 | 0.70 | 44 | 74.9 |
| **O3 lệnh nhỏ lẻ, ½ bước giá + impact** | **0.159** | **0.057** | **90%** | **−0.019** | **0.71** | 28 | **99.5** |
| O4 chỉ ½ bước giá (bỏ impact) | 0.134 | 0.045 | 85% | −0.045 | 0.69 | 27 | 98.1 (≈93 nếu trừ điểm vì không phụ thuộc cỡ lệnh) |
| O5 lệnh 100 triệu cả NAV, ½ bước giá + impact (so với chi phí lệnh 100tr) | 0.204 | 0.088 | 70% | −0.001 | 0.60 | 31 | 83.6 |
| O6 = O3 + vẫn in 0.88% của quỹ cạnh bên | — | như O3 | | | | | 94.5 (trừ điểm D: còn số hằng gây nhầm) |
| O7 đi sổ lệnh VPS live mỗi lần quét | — | ≈0 tại thời điểm quét | | | | | 89.5 (API mới, phụ thuộc giờ quét, không kiểm chứng lại được) |

Ghi chú:
- **Gán sàn trong scanner:** mã thuộc danh sách Top HNX của Fialda được tính là HNX, còn lại tính là HOSE (UPCoM bị tính như HOSE). Với cách gán này O3 đạt MAE 0.062 pp và 87% mã lệch ≤ ±0.10 pp, so với 0.057 / 90% khi biết đúng sàn.
- **Kiểm chứng hàm production:** `estimate_retail_slippage_pct` chạy lại trên cùng 104 dòng cho đúng MAE 0.057, 90%, lệch −0.019.

## 5. Quyết định

Chọn **O3** (99.5/100):

$$\text{Slippage}_{retail}(\%) = \frac{\tfrac{1}{2}\,\text{tick}(P,\text{sàn})}{P} \times 100 + k \left(\frac{Q_{retail}}{ADV20}\right)^{\alpha},\quad k = 2.5,\ \alpha = 0.6$$

- **Bước giá (tick):**
  - HOSE: 10đ khi giá < 10.000; 50đ khi giá < 50.000; 100đ từ 50.000 trở lên.
  - HNX / UPCoM: 100đ.
- **Cỡ lệnh:** $Q_{retail}$ = `max(target_shares, 100)` của `calculate_retail_t25_position_size(RETAIL_REFERENCE_NAV_VND = 100tr, giá, SL cấu trúc cuối cùng)`. Đây chính là lệnh mà báo cáo khuyến nghị.
- **Nơi tính:** bước 5 của `enrich_candidates_with_trailing_stop_and_history`, sau khi SL cấu trúc đã chốt.
- **Trường mới:** `FialdaCandidate.retail_order_shares` và `FialdaCandidate.exchange`.
- **Sức chứa quỹ giữ nguyên:** `max_shares_capacity` (10% ADV20) và `calculate_portfolio_capacity` không đổi, nhưng nhãn báo cáo ghi rõ là "Sức chứa quỹ (10% ADV20)".
- **Báo cáo text:**
  - Bảng: cột "KL MUA MAX" đổi thành "SỨC CHỨA QUỸ", cột "TRƯỢT %" đổi thành "TRƯỢT LẺ".
  - Chi tiết: `Sức chứa quỹ (10% ADV20): N cp | Trượt giá lệnh nhỏ lẻ (M cp): ~x%`.
- **Báo cáo Markdown:** cùng cách ghi.

## 6. Trước / sau

Ví dụ thật lấy trong tập nghiên cứu:

| Mã | Sàn | Giá | Lệnh nhỏ lẻ | Chi phí thật | Trước (O0) | Sau (O3) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| ACB | HOSE | 20.10 | 900 cp | 0.124% | 0.88% | 0.136% |
| BAF | HOSE | 30.80 | 600 cp | 0.081% | 0.88% | 0.106% |
| BID | HOSE | 29.35 | 600 cp | 0.085% | 0.88% | 0.098% |
| ABB | UPCoM | 13.70 | 1.400 cp | 0.366% | 0.88% | 0.420% khi biết sàn (scanner gán HOSE: 0.237%) |

Trên toàn tập, sai số TB giảm từ 0.707 pp xuống 0.057 pp. Ước tính trước đây có 1 giá trị duy nhất, nay có 28 giá trị khác nhau.

## 7. Hệ quả và giới hạn

- **Không đổi quyết định nào:** trượt giá không tham gia cổng MUA/WATCHLIST, xếp hạng, SL/TP hay time-stop. Số mã MUA và thứ tự Top không đổi.
- **Feature ML `slippage_est_pct_t0` đổi nghĩa từ 07/12/2026:**
  - Dòng cũ ≈ 0.88 là hằng số (lệnh quỹ). Dòng mới là trượt giá lệnh nhỏ lẻ.
  - **Không sửa dữ liệu lịch sử.** Khi huấn luyện, nên bỏ feature này cho các dòng trước ngày đổi, hoặc thêm biến chỉ thị theo ngày.
- **Ảnh chụp sau giờ đóng cửa:** dữ liệu lấy khoảng 16:45 ngày 07/12/2026, một lần duy nhất. Spread trong phiên có thể khác.
  - Đề xuất kiểm lại bằng ảnh chụp trong phiên (10:00 và 14:00) trước khi dùng con số này để ra quyết định.
- **Spread rộng hơn 1 bước giá:** 21/104 mã có spread thực > 1 tick. O3 ước tính thấp những mã này (chủ yếu mã giá thấp hoặc ít thanh khoản). Sai số tuyệt đối lớn nhất vẫn là các mã UPCoM / thanh khoản mỏng.
- **Gán sàn gần đúng:** chỉ dựa trên danh sách Top HNX của Fialda; UPCoM bị tính như HOSE nên bị ước tính thấp. Đây là giới hạn đã nêu, không phải dữ liệu giả.
- **Chưa gồm phí và thuế:** chỉ tính trượt giá 1 chiều so với giá giữa. Phí 0.4% khứ hồi vẫn tính riêng như trước.

## 8. Use case đã kiểm

- Là **nhà đầu tư cá nhân NAV 100 triệu**, tôi muốn thấy trượt giá của đúng lệnh tôi sẽ đặt, kèm số cổ phiếu, để biết chi phí thật. → `test_enrich_replaces_fund_slippage_with_retail_slippage`, `test_reports_label_fund_capacity_and_retail_order_separately`
- Là **người quản lý quỹ**, tôi muốn vẫn thấy sức chứa 10% ADV20 nhưng ghi rõ là của quỹ, để không nhầm với lệnh nhỏ lẻ. → `test_retail_slippage_far_below_fund_capacity_slippage`
- Là **người huấn luyện ML**, tôi muốn feature trượt giá thay đổi theo mã thay vì là hằng số, để feature có giá trị phân biệt. → `test_old_constant_problem_is_gone`
- Là **nhà đầu tư mua mã HNX**, tôi muốn ước tính tính đúng bước giá 100đ, để không bị báo chi phí thấp hơn thực tế. → `test_scan_marks_hnx_symbols_and_uses_retail_slippage`, `test_hnx_costs_more_than_hose_at_same_price`
- *Nếu dữ liệu ADV20 bằng 0 hoặc giá lỗi thì sao?* → chỉ trả về ½ bước giá, hoặc 0. Không ném lỗi. → `test_half_tick_only_when_no_adv_or_no_order`, `test_invalid_price_returns_zero`

## 9. Kiểm thử

- `tests/test_retail_slippage_f8.py`: 21 test, bao gồm biên bước giá HOSE/HNX/UPCoM, công thức, khác biệt giữa lệnh quỹ và lệnh nhỏ lẻ, luồng scanner gán sàn HNX, và nhãn báo cáo.
- Toàn bộ suite: **266 passed**.
