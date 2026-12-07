# ADR-039: Kỳ vọng âm — nghiên cứu luật thay thế trên dữ liệu thật và công bố hiệu quả thực tế (P0-3, 6.3)

- **Trạng thái:** Accepted (2026-12-07) — chủ dự án duyệt "ok merge", triển khai qua PR #14
- **Phạm vi:**
  - Mới: `src/risk_engine/track_record.py`.
  - Sửa: `src/hud/terminal.py` (dải công bố + phụ đề), `src/collector/fialda_scanner.py` (báo cáo Markdown), `src/risk_engine/signal_tracker.py` (scorecard), README.
- **Liên quan:** ADR-035 (cổng MUA), ADR-036 (time-stop), ADR-032 (T+2.5, nhãn TP1), ADR-033 (không dữ liệu giả).
- **Không đổi:** luật giao dịch (cổng lọc, SL/TP, time-stop, xếp hạng) và dữ liệu lịch sử.

## 1. Bối cảnh

Audit P0-3: hiệu quả live âm, trái ngược với báo cáo cũ "Sharpe 1.65" vốn chạy trên dữ liệu giả lập.

Audit mục 6.3: các trụ cột ghi trong tài liệu nhưng **không** được gọi trong luồng quét live:
- Piotroski F-Score tự tính;
- định giá phân vị P/E–P/B;
- Order Flow Imbalance;
- Chandelier trailing stop;
- phòng hộ VN30F1M.

Lộ trình audit mục 5: *"Đánh giá lại chiến lược bằng backtest dữ liệu thật …, nới stop theo ATR; chưa khuyến nghị công khai đến khi expectancy dương có kiểm định."*

**Sổ cái thật** (`signal_history_ml.jsonl`, 95 lệnh đã đóng, T0 từ 26/10 đến 25/11/2026):

| Cách tính PnL | PnL TB/lệnh | KTC 95% | Có lãi | Cắt lỗ |
| :--- | ---: | ---: | ---: | ---: |
| `pnl_pct` thô (giá lúc phát hiện, con số audit dùng) | −2,11% | −3,01 … −1,20% | 29,5% | 73,7% |
| PnL chuẩn hóa theo giá thoát (cùng cách bảng vị thế hiển thị) | **−3,23%** | **−4,00 … −2,46%** | 14,7% | 73,7% |

Hai cách tính chênh nhau vì lỗi P1-2: giá ghi lúc phát hiện cắt lỗ thường cao hơn giá stop thật.

## 2. Phương pháp (dữ liệu thật)

- **Dữ liệu:** OHLCV ngày Entrade cho toàn bộ vũ trụ `default_replay_universe()`, từ 06/2023 đến 07/12/2026. Bảng quan sát point-in-time của `gate_replay` có 38.576 quan sát. Áp cổng MUA ADR-035 còn **27.182 lệnh**.
- **Thoát lệnh:** đúng luật production `simulate_t25_exit`: T+1 đóng băng, T+2 xét giá đóng, từ T+3 dùng True-Low và khớp tại min(SL, giá mở), phí 0,4%, time-stop ADR-036.
- **Chống overfit:** chọn phương án trên **IS 2024–25**, kiểm trên **OOS 2026** (ngoài mẫu).
  - Khoảng tin cậy 95% của PnL TB tính bằng bootstrap theo ngày (2.000 lần lấy mẫu), vì các lệnh cùng ngày tương quan với nhau.
  - NAV và MDD tính theo danh mục 5 vị thế × 20% NAV, trung bình 30 hoán vị Monte Carlo.
- **Không kiểm được:** dữ liệu cơ bản theo thời điểm (F-Score, P/E lịch sử), vì không có lịch sử Fialda và không có thông tin đăng nhập trên máy nghiên cứu. Order Flow cũng không kiểm được vì cần dữ liệu khớp lệnh trong phiên, mà Entrade chỉ có nến ngày.

## 3. Thang chấm 100 điểm

| Nhóm | Tiêu chí | Điểm |
| :--- | :--- | ---: |
| A. Kỳ vọng OOS (45) | PnL TB OOS > 0 | 25 |
| | Cận dưới KTC 95% OOS > 0 | 20 |
| B. Ổn định (20) | IS > 0 | 10 |
| | Dấu của IS và OOS cùng chiều | 10 |
| C. Danh mục (20) | NAV OOS ≥ 0 | 10 |
| | MDD OOS tốt hơn hiện tại | 10 |
| D. Triển khai (15) | Đủ lệnh (≥ 1.000 OOS) | 5 |
| | Làm được live bằng dữ liệu hiện có | 5 |
| | Đơn giản | 5 |

**Cổng ≥ 90 điểm bắt buộc phải có A đủ 45/45.** Nghĩa là không đổi luật giao dịch nếu chưa có kỳ vọng dương được kiểm định ngoài mẫu.

## 4. Kết quả (cùng 27.182 điểm vào, chỉ đổi luật lọc / thoát)

| Phương án | IS: PnL TB [KTC 95%] | IS NAV | OOS: lệnh | OOS: PnL TB [KTC 95%] | OOS có lãi | OOS NAV | OOS MDD |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V0 hiện tại (ADR-035 + ADR-036) | −0,01% [−0,33; +0,32] | +9,5% | 8.302 | −1,41% [−1,77; −1,06] | 26,8% | −31,0% | −36,7% |
| V1 SL 2,0 ATR | −0,02% | +15,0% | 8.298 | −1,40% [−1,78; −1,03] | 26,7% | −32,5% | −37,8% |
| V2 SL 2,5 ATR *(audit đề xuất)* | +0,10% | +12,9% | 8.292 | −1,54% [−1,94; −1,14] | 26,7% | −30,0% | −35,4% |
| V3 SL 3,0 ATR | +0,15% | +16,0% | 8.289 | −1,56% [−1,97; −1,14] | 26,9% | −30,0% | −35,8% |
| V4 chỉ vào khi VN-Index > MA50 | −0,33% | −6,7% | 4.046 | −1,81% [−2,26; −1,33] | 20,0% | −21,4% | −27,9% |
| V5 chỉ vào khi VN-Index > MA200 | −0,38% | −13,1% | 5.671 | −1,62% [−2,04; −1,19] | 23,0% | −25,3% | −32,6% |
| V6 sức mạnh 60 phiên > VN-Index | +0,01% | +19,8% | 4.005 | −1,44% [−1,88; −0,98] | 28,4% | −38,7% | −45,7% |
| V7 MA20 đi lên & giá > MA20 | −0,07% | −5,7% | 4.072 | −1,59% [−2,02; −1,16] | 24,2% | −30,0% | −38,4% |
| V8 Chandelier 3 ATR, giữ tối đa 30 phiên *(module chưa dùng)* | **+0,21%** [−0,24; +0,67] | +19,6% | 8.210 | **−2,22%** [−2,59; −1,87] | 24,0% | −38,4% | −42,5% |
| V9 Chandelier 2 ATR, giữ tối đa 20 phiên | −0,03% | +14,2% | 8.299 | −1,49% [−1,84; −1,15] | 29,2% | −42,1% | −45,9% |
| V10 MA50 + SL 2,5 ATR | −0,32% | −1,8% | 4.046 | −2,11% [−2,63; −1,55] | 19,0% | −24,8% | −30,6% |
| V11 MA50 + Chandelier 3 ATR | −0,26% | +3,4% | 4.046 | −2,60% [−2,98; −2,19] | 21,9% | −17,0% | −22,9% |
| V12 MA50 + RS60 + Chandelier 3 ATR | −0,30% | +3,3% | 1.690 | −2,20% [−2,79; −1,53] | 25,0% | −17,1% | −24,3% |
| V13 MA200 + RS60 + SL 2,5 ATR | −0,39% | −2,0% | 2.474 | −1,75% [−2,42; −1,07] | 24,1% | −22,5% | −32,2% |

**Mốc so sánh** (cùng dữ liệu):

| Mốc | IS 2024–25 | OOS 2026 |
| :--- | ---: | ---: |
| Toàn bộ pool, không qua cổng lọc, cùng luật thoát | +0,23%/lệnh | −1,21%/lệnh |
| VN-Index mua & giữ | **+57,7%** (1.132 → 1.784) | −7,3% (1.788 → 1.658) |

**Điểm:** không phương án nào đạt nhóm A, vì cả 14 phương án đều có OOS âm với KTC nằm hoàn toàn dưới 0. Điểm cao nhất ≤ 35/100.

## 5. Phát hiện

1. **Kỳ vọng âm không do một tham số.** Nới stop theo ATR (đề xuất của audit) **không** cứu được: OOS −1,41% thành −1,54…−1,56%.
2. **Overfit dễ xảy ra.** Chandelier 3 ATR là phương án tốt nhất ở IS (+0,21%, NAV +19,6%) nhưng **tệ nhất nhóm** ở OOS (−2,22%). Nếu chỉ nhìn IS sẽ chọn sai.
3. **Lọc xu hướng khi vào lệnh giảm thua lỗ danh mục nhưng làm kỳ vọng mỗi lệnh tệ hơn.** VN-Index > MA50 cho NAV OOS −31% → −21% vì ít lệnh hơn, nhưng PnL/lệnh từ −1,41% xuống −1,81%.
4. **Cổng lọc hiện tại làm giảm kỳ vọng so với không lọc** (IS +0,23% → −0,01%; OOS −1,21% → −1,41%). Chiến lược cũng thua xa mua & giữ VN-Index trong giai đoạn tăng 2024–25.
5. **Module "Quantamental" không chạy live** (mục 6.3). Đã xác nhận bằng mã nguồn: `calculate_piotroski_score`, `valuation.py`, `order_flow.py`, `update_trailing_stop`, `calculate_portfolio_beta_hedge` không được luồng quét gọi.
   - Trong số này chỉ Chandelier kiểm được trên nến ngày, và kết quả là không cải thiện (V8, V9).
   - Không nối các module còn lại vào luồng live khi chưa kiểm định được. Làm vậy sẽ là "ăn gian" theo luật dự án.

## 6. Quyết định

Không phương án nào qua cổng ≥ 90, nên **không đổi luật giao dịch**. Thay vào đó, làm đúng lộ trình audit *"chưa khuyến nghị công khai đến khi expectancy dương có kiểm định"*:

1. **`src/risk_engine/track_record.py` (mới):**
   - `compute_track_record` thống kê lệnh **đã đóng** trong sổ cái thật, dùng PnL chuẩn hóa theo giá thoát (cùng hàm `evaluate_t0_signal_quality_and_diagnosis` của bảng vị thế, nên hai nơi luôn khớp).
   - Kết quả gồm PnL TB, KTC 95%, tỷ lệ có lãi, tỷ lệ cắt lỗ.
   - `proven_positive` chỉ đúng khi có **≥ 100 lệnh** và **cận dưới KTC 95% > 0**.
2. **Công bố ở cả 3 nơi người dùng thấy:**
   - dải đầu dashboard công khai: đỏ khi chưa dương, xanh khi đã chứng minh;
   - báo cáo Markdown (GitHub Summary / `reports/latest_scan.md`);
   - scorecard `data/advisory_scorecard.md`.

   Nội dung hiện tại: *"⚠️ HIỆU QUẢ THỰC TẾ CHƯA DƯƠNG: 95 lệnh đã đóng (T0 26/10/2026–25/11/2026): PnL TB −3.23%/lệnh (KTC 95% −4.00…−2.46%), có lãi 14.7%, cắt lỗ 73.7%. Chiến lược chưa chứng minh kỳ vọng dương trên dữ liệu thật (ADR-039) — thông tin tham khảo, KHÔNG phải khuyến nghị đầu tư."*

   Câu này **tự đổi** theo sổ cái. Không hardcode con số nào.
3. **Phụ đề dashboard ghi đúng thực tế.** Câu cũ "Phân Tích Cơ Bản Học Thuật Stanford (F-Score) & Vi Cấu Trúc Sổ Lệnh (OFI & Volume Profile)" đổi thành "Xếp hạng động lượng & dòng tiền (Fialda Expert, IBD, RRG) • Volume Profile nến ngày • F-Score chỉ hiển thị tham khảo".
4. **README:** thêm mục 4.29 ghi rõ module nào chạy live, module nào chưa.

## 7. Hệ quả và giới hạn

- **Dashboard công khai luôn hiện cảnh báo đỏ** cho tới khi sổ cái thật chứng minh được kỳ vọng dương.
- **Không kết luận về dữ liệu cơ bản:** không có dữ liệu cơ bản theo thời điểm. Muốn kiểm F-Score / P/E cần nguồn lịch sử BCTC có ngày công bố. Đề xuất đây là bước nghiên cứu tiếp theo, nếu chủ dự án cung cấp được nguồn.
- **Replay không tái hiện đủ luồng live:** tín hiệu Fialda Expert, IBD và RS không có lịch sử, nên replay dùng pool thay thế từ OHLCV (giống ADR-035/036).
- **KTC chuẩn của sổ cái live là xấp xỉ:** các lệnh cùng ngày có tương quan, nên khoảng thật có thể rộng hơn. Ngưỡng 100 lệnh và cận dưới > 0 là điều kiện cần, chưa đủ để coi là khuyến nghị.

## 8. Use case đã kiểm

- Là **nhà đầu tư xem dashboard công khai**, tôi muốn thấy hiệu quả thật của các khuyến nghị đã đóng, để không hiểu nhầm đây là khuyến nghị đã kiểm chứng. → `test_dashboard_shows_banner_from_closed_signals`
- Là **chủ dự án**, tôi muốn câu cảnh báo tự chuyển sang xanh khi sổ cái chứng minh được kỳ vọng dương (≥ 100 lệnh, KTC > 0), mà không phải sửa code. → `test_proof_needs_enough_trades_and_ci_above_zero`
- *Nếu mới có ít lệnh mà trung bình dương thì sao?* → vẫn đỏ. → `test_positive_mean_with_small_sample_is_not_proof`
- *Nếu một lệnh vừa đóng chưa vào kho lưu trữ thì sao?* → scorecard vẫn đếm, và chỉ đếm 1 lần. → `test_scorecard_counts_archive_plus_just_closed_once`
- *Nếu bản ghi cắt lỗ có `pnl_pct` dương do giá lúc phát hiện* (lỗi P1-2) *thì sao?* → dùng PnL chuẩn hóa, nên con số khớp với bảng vị thế. → `test_closed_positions_stopped_out_exit_price_and_negative_pnl_invariant`

## 9. Kiểm thử

- `tests/test_track_record_p0_3.py`: 8 test.
- Toàn bộ suite: **274 passed** (trên nhánh này).
- Script nghiên cứu chạy ngoài repo (scratch), không ghi vào `data/`.
