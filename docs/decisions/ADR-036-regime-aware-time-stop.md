# ADR-036: Time-stop theo xu hướng VN-Index (F-11)

- **Trạng thái:** Accepted (2026-12-07) — chủ dự án duyệt "ok merge", triển khai qua PR #5
- **Phạm vi:** `src/risk_engine/time_stop.py` (mới), `src/risk_engine/signal_tracker.py`, `src/collector/fialda_scanner.py`, `src/collector/vn_market_client.py`, `src/backtesting/gate_replay.py`, `src/backtesting/walk_forward.py`, `src/hud/terminal.py`
- **Liên quan:** Thay thế một phần ADR-024 (Time-Stop T+7). Không đổi ADR-032 (cổng T+2.5, nhãn TP1), SL/TP, thời gian giữ tối đa 20 phiên.

## 1. Bối cảnh

Rà soát chủ dự án ngày 07/12/2026 (mục F-11) nêu vấn đề: time-stop tất toán sau 7 phiên nếu lãi < 3%, trong khi TP1 cần ≥ 7.15%. Vì vậy nhiều lệnh bị "hết giờ" trước khi kịp chạm TP1.

Số liệu sổ cái thật (98 lệnh đã đóng, tính đến 07/12/2026):

| Kết cục | Số lệnh |
| :--- | ---: |
| `STOP_LOSS` | 70 |
| `TIME_OUT` (nhãn TIME_OUT) | 23 |
| `TIME_OUT` nhưng đã chạm TP1 (`WIN_TP1`) | 3 |
| `WIN_TP2` | 2 |

Ở 26 lệnh TIME_OUT, TP1 cần lãi từ +4.5% đến +8.7%. Các lệnh này bị đóng sau 8–13 phiên giao dịch, với PnL từ −4.3% đến +2.9%.

**Câu hỏi nghiên cứu:** nới time-stop có làm kết quả tốt hơn không, và tốt hơn trong điều kiện nào?

## 2. Phương pháp (dữ liệu thật, không dữ liệu giả)

- **Dữ liệu:** OHLCV ngày thật từ Entrade cho 180 mã, 877 phiên (01/06/2023 → 07/12/2026), tải trên RAM, không ghi vào `data/`.
- **Tập lệnh:** các mã đạt **MUA** theo cổng ADR-035 trên pool thay thế point-in-time của `gate_replay`, gồm 27.182 lệnh. Chia hai giai đoạn: **IS 2024–25** (18.695 lệnh) và **OOS 2026** (8.302 lệnh).
- **Thoát lệnh:** dùng đúng `simulate_t25_exit`:
  - T+1 đóng băng; T+2 xét giá đóng cửa.
  - Từ T+3 dùng True-Low SL, khớp tại min(SL, giá mở cửa).
  - Đóng cửa ≥ TP1 thì dời SL về hòa vốn; chạm TP2 thì chốt.
  - Giữ tối đa 20 phiên; phí khứ hồi 0.4%.
  - Chỉ luật time-stop thay đổi giữa các phương án.
- **Danh mục:** tối đa 5 vị thế × 20% NAV. NAV cuối kỳ và MDD lấy trung bình 30 hoán vị Monte Carlo của thứ tự chọn lệnh.
- **Đối chứng sổ cái thật:** mô phỏng lại 96 tín hiệu thật của sổ cái (điểm vào, SL, TP1, TP2 gốc) trên nến Entrade theo từng phương án.
- **Xu hướng thị trường:** VN-Index đóng cửa > SMA50 tính đến **chính phiên xét time-stop**, nên không nhìn trước. Tỷ lệ phiên VN-Index trên MA50: IS **71.9%**, OOS **46.7%**.

### Phát hiện chính
1. **Nới time-stop đơn thuần chỉ có lợi trong thị trường tốt.** Ví dụ bỏ hẳn time-stop:
   - IS: NAV −4.9% → +16.2%.
   - OOS: NAV −31.6% → −37.9%, PnL/lệnh −1.30% → −1.95%, tỷ lệ cắt lỗ 30.4% → 58.4%.

   Win TP1 tăng, nhưng các lệnh thêm vào phần lớn kết thúc bằng cắt lỗ.
2. **Luật 7 phiên/3% hiện tại không phải nguyên nhân chính của kết quả âm năm 2026.** Trong năm thị trường yếu, nó bảo vệ vốn tốt hơn mọi biến thể nới tĩnh.
3. **Nới chỉ khi VN-Index trên MA50** giữ được phần lợi của IS mà OOS không xấu đi ngoài vùng nhiễu Monte Carlo.

## 3. Thang chấm 100 điểm

Thang được định nghĩa sau hai vòng thăm dò (12 biến thể tĩnh, 12 biến thể theo xu hướng) và **trước** vòng chấm cuối. Tham số của phương án theo xu hướng được chọn bằng lưới 65 tổ hợp **xếp hạng trên IS** (ΔNAV + ΔMDD), rồi kiểm chứng trên OOS.

| Nhóm | Tiêu chí | Điểm tối đa | Cách tính (so với O0) |
| :--- | :--- | ---: | :--- |
| A. Danh mục (40) | IS ΔNAV | 10 | tuyến tính từ 0 đến +5 điểm % |
| | IS ΔMDD | 10 | tuyến tính từ 0 đến +3 điểm % |
| | OOS ΔNAV | 10 | đủ điểm khi ≥ −1; về 0 tại −4 |
| | OOS ΔMDD | 10 | đủ điểm khi ≥ −1; về 0 tại −4 |
| B. Từng lệnh (25) | IS ΔPnL/lệnh | 5 | đủ điểm khi ≥ 0; về 0 tại −0.2 |
| | OOS ΔPnL/lệnh | 10 | đủ điểm khi ≥ −0.05; về 0 tại −0.35 |
| | OOS ΔSL% | 5 | đủ điểm khi ≤ +1; về 0 tại +6 |
| | Win TP1 tăng ở cả IS và OOS | 5 | có / không |
| C. Độ bền (20) | Lân cận tham số (±1 phiên, ±1%) | 10 | tỷ lệ lân cận có ΔNAV ≥ −2 ở cả IS và OOS |
| | Sổ cái thật ΔPnL/lệnh | 5 | đủ điểm khi ≥ 0; về 0 tại −0.3 |
| | Số tham số mới ≤ 2 | 5 | |
| D. Vận hành (15) | Thiếu dữ liệu thì dùng luật cũ (fail-safe) | 5 | |
| | Thời gian giữ TB | 5 | ≤ 10 phiên: 5 điểm; ≤ 12 phiên: 3 điểm |
| | Quay lui bằng biến môi trường | 5 | |

## 4. Phương án và kết quả

Số liệu ghi theo dạng IS · OOS. "Sổ cái" là PnL/lệnh khi mô phỏng lại 96 tín hiệu thật.

| # | Phương án | NAV MC | MDD MC | PnL ròng/lệnh | Win TP1 % | SL % | Giữ TB (phiên) | Sổ cái | Điểm |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| O0 | **ADR-024 hiện tại**: 7 phiên & lãi < 3% | −4.9 · −31.6 | −37.6 · −37.7 | −0.09 · −1.30 | 17.8 · 14.5 | 21.5 · 30.4 | 7.9 · 7.1 | −4.13 | 68 |
| O1 | Bỏ time-stop (chỉ còn tối đa 20 phiên) | +16.2 · −37.9 | −29.3 · −43.0 | +0.09 · −1.95 | 28.9 · 21.0 | 44.4 · 58.4 | 14.1 · 12.4 | −4.54 | 55 |
| O2 | 10 phiên & < 3% | +4.0 · −34.0 | −32.4 · −39.6 | −0.03 · −1.54 | 22.1 · 17.1 | 28.9 · 40.4 | 10.0 · 8.9 | −4.33 | 68 |
| O3 | 7 phiên & < 0% (chỉ cắt lệnh lỗ) | +11.8 · −33.4 | −29.1 · −38.9 | +0.03 · −1.53 | 24.2 · 18.1 | 22.9 · 31.9 | 10.1 · 8.8 | −4.34 | 82 |
| O4 | 5 phiên & < 1% (siết hơn) | +0.7 · −36.7 | −34.7 · −42.0 | −0.06 · −1.21 | 18.8 · 14.9 | 16.0 · 22.0 | 7.5 · 6.6 | −4.07 | 70 |
| O5 | 12 phiên & < 3% | +9.3 · −35.4 | −30.1 · −41.5 | +0.01 · −1.67 | 24.4 · 18.3 | 32.6 · 45.7 | 11.1 · 9.9 | −4.36 | 50 |
| O6 | MA50: trên → bỏ time-stop; dưới → O0 | +13.0 · −29.7 | −29.5 · −36.6 | −0.00 · −1.65 | 26.5 · 17.0 | 35.7 · 40.7 | 12.2 · 9.1 | −4.13 | 75 |
| **O7** | **MA50: trên → 7 phiên & < 0%; dưới / không rõ → O0 (CHỌN)** | **+9.5 · −31.0** | **−30.3 · −36.7** | **−0.01 · −1.41** | **23.1 · 15.9** | **22.5 · 30.8** | **9.6 · 7.8** | **−4.13** | **98** |
| O8 | MA50: trên → 8 phiên & < 0%; dưới → O0 | +13.3 · −30.8 | −29.2 · −37.8 | −0.00 · −1.46 | 23.8 · 16.1 | 24.3 · 32.6 | 10.0 · 8.0 | −4.13 | 95 |
| O9 | MA50: trên → 5 phiên & < −1%; dưới → O0 | +10.1 · −28.2 | −31.0 · −35.1 | +0.01 · −1.37 | 23.1 · 15.6 | 18.9 · 27.1 | 9.4 · 7.6 | −4.13 | 97 |
| O10 | Xếp hạng IS cao nhất: trên → bỏ time-stop; dưới → 8 phiên & < 3% | +15.5 · −30.9 | −26.8 · −37.4 | +0.00 · −1.71 | 26.9 · 17.6 | 36.8 · 43.2 | 12.5 · 9.6 | −4.16 | 74 |

**Lân cận của O7** (ΔNAV IS · OOS so với O0):

| Biến thể lân cận | IS NAV | OOS NAV |
| :--- | ---: | ---: |
| 6 phiên & < 0% | +5.6 | −31.6 |
| 8 phiên & < 0% | +13.3 | −30.8 |
| 7 phiên & < −1% | +10.9 | −31.5 |
| 7 phiên & < +1% | +7.0 | −32.5 |

Cả bốn đều nằm trong vùng an toàn của tiêu chí C1.

**Vì sao chọn O7 thay vì O9 (97 điểm, OOS đẹp hơn)?**
- O7 có điểm cao hơn theo thang.
- Lân cận của O9 không bền: "5 phiên & < 0%" cho OOS NAV −2.9 điểm %.
- O7 là luật dễ giải thích nhất: thị trường khỏe thì chỉ tất toán lệnh đang lỗ sau 7 phiên.

O0 chỉ đạt 68 vì không cải thiện được giai đoạn thị trường tốt và các tham số lân cận của nó kém bền.

## 5. Quyết định

**Luật** (`src/risk_engine/time_stop.py`, `REGIME_ADR036_POLICY`):

| Trạng thái VN-Index tại phiên xét | Tất toán khi |
| :--- | :--- |
| Đóng cửa > SMA50 | ≥ 7 phiên giao dịch và lãi < 0% |
| Đóng cửa ≤ SMA50 | ≥ 7 phiên và lãi < 3% (giữ nguyên ADR-024) |
| Không có dữ liệu / chưa đủ 50 phiên | ≥ 7 phiên và lãi < 3% (giữ nguyên ADR-024) |

**Áp dụng ở đâu:**
- **Live:** mỗi lần quét, `FialdaScanner.get_market_uptrend()` lấy chuỗi đóng cửa VN-Index từ Entrade (`VNMarketClient.get_index_daily_closes`). Kết quả gán vào `SignalTracker.market_uptrend` (cả luồng ghi sổ cái và luồng `enrich`), và được ghi ra log `Time-stop ADR-036: VN-Index trên/dưới MA50 -> luat …`. Câu tư vấn TIME_OUT nêu rõ luật và trạng thái thị trường đã dùng.
- **Một nguồn sự thật:** `SignalTracker`, `gate_replay.simulate_t25_exit` và `WalkForwardCoordinator` cùng dùng `TimeStopPolicy`.
- **Quay lui không sửa code:** đặt Repository variable / biến môi trường `NEIRO_TIME_STOP_POLICY=legacy` để dùng lại ADR-024.
- **Tái lập số liệu:** `python -m src.backtesting.gate_replay --real-data --compare-time-stop`. Lệnh này cho ra đúng các con số O0/O7 ở trên. Số liệu ADR-035 được tính với time-stop ADR-024; muốn tái lập thì chạy với `NEIRO_TIME_STOP_POLICY=legacy`.

## 6. Trước / sau

Chạy bằng chính code production (`--compare-time-stop`):

| Chỉ số | IS 2024–25: ADR-024 → ADR-036 | OOS 2026: ADR-024 → ADR-036 | Toàn kỳ: ADR-024 → ADR-036 |
| :--- | :--- | :--- | :--- |
| Win TP1 | 17.8% → **23.1%** | 14.5% → **15.9%** | 16.8% → **20.9%** |
| PnL ròng/lệnh | −0.09% → −0.01% | −1.30% → **−1.41%** | −0.46% → −0.44% |
| Tỷ lệ cắt lỗ | 21.5% → 22.5% | 30.4% → 30.8% | 24.2% → 25.0% |
| Giữ trung bình | 7.9 → 9.6 phiên | 7.1 → 7.8 phiên | 7.6 → 9.0 phiên |
| NAV danh mục (MC) | −4.9% → **+9.5%** | −31.6% → −31.0% | −37.3% → **−23.6%** |
| MDD danh mục (MC) | −37.6% → **−30.3%** | −37.7% → −36.7% | −49.6% → **−42.8%** |

**Hiện trạng live ngày 07/12/2026:** VN-Index 1657.8 < MA50 1720.2, nên luật đang dùng vẫn là 7 phiên & < 3%. **Hành vi hôm nay không đổi**; luật mới chỉ có tác dụng khi VN-Index lấy lại MA50.

## 7. Hệ quả và giới hạn (không che giấu)

**Rủi ro và giới hạn của số liệu:**
- **OOS 2026: PnL/lệnh xấu hơn 0.11 điểm %.** NAV và MDD danh mục OOS nhích tốt hơn một chút nhưng nằm trong vùng nhiễu Monte Carlo (±1–2 điểm %). Lợi ích chính rơi vào giai đoạn thị trường tốt.
- **Kỳ vọng nền của chiến lược vẫn âm.** ADR-036 không làm chiến lược có lãi; vấn đề gốc nằm ở chất lượng chọn mã (P0-3 trong bản rà soát).
- **Đối chứng sổ cái thật không có tín hiệu phân biệt.** 96 tín hiệu thật (10–12/2026) chủ yếu rơi vào giai đoạn VN-Index dưới MA50, và mô phỏng lại cho kết quả trùng O0 (−4.13%/lệnh). Vì vậy chưa có bằng chứng live cho phần luật nới.
- **Độ lệch giữa live và replay:** live dùng giá chỉ số mới nhất trong phiên, còn replay dùng giá đóng cửa. Quanh ngưỡng MA50, trạng thái thị trường có thể đổi trong ngày.

**Những gì không đổi:**
- Không sửa nhãn dữ liệu lịch sử.
- Lệnh đã đóng không bị mở lại (Terminal State Latch).
- Lệnh đang mở chỉ được xét bằng luật mới kể từ lần quét kế tiếp.
- Không đổi cổng T+2.5, nhãn TP1, SL, TP, thời gian giữ tối đa 20 phiên.
- Script một lần `scripts/reconcile_signal_ledger.py` (logic cũ) không đụng tới.
- `WalkForwardCoordinator` giữ mã lý do `TIME_STOP_T7` để tương thích báo cáo cũ.

## 8. Use case đã kiểm

| Use case | Kiểm bằng |
| :--- | :--- |
| Là nhà đầu tư đang cầm lệnh lãi +1% sau 7 phiên khi VN-Index trên MA50, tôi muốn được giữ tiếp để lệnh có cơ hội chạm TP1. | `test_update_signals_applies_regime_on_real_ledger_flow[True-ACTIVE]` |
| Là nhà đầu tư đang cầm lệnh lỗ sau 7 phiên, tôi muốn được tất toán bất kể thị trường để giải phóng vốn. | `test_ledger_uptrend_keeps_flat_winner_and_cuts_loser` |
| Là chủ dự án, tôi muốn hệ thống tự dùng luật cũ khi API chỉ số lỗi, để không nới rủi ro vì thiếu dữ liệu. | `test_ledger_downtrend_or_unknown_keeps_adr024[None]`, `test_scanner_regime_is_none_without_real_token` |
| Là chủ dự án, tôi muốn quay về luật ADR-024 bằng một biến cấu hình, để không phải sửa code khi cần. | `test_policy_env_switch`, `test_ledger_legacy_rollback_ignores_regime` |
| Là người kiểm định, tôi muốn replay dùng đúng luật live và xu hướng tại chính phiên xét, để số liệu không nhìn trước. | `test_uptrend_series_is_point_in_time`, `test_replay_regime_switch_mid_trade_uses_session_regime` |

## 9. Kiểm thử

`tests/test_time_stop_adr036.py` (18 test) kiểm:
- Biên luật và ràng buộc không kích hoạt trước T+2.
- Fail-safe khi thiếu dữ liệu; công tắc biến môi trường.
- MA50 point-in-time, không nhìn trước.
- Sổ cái giữ lệnh lãi đi ngang khi thị trường khỏe, cắt lệnh lỗ; giữ luật ADR-024 khi thị trường yếu hoặc không rõ.
- Quay lui legacy.
- Luồng `update_signals` thật; `enrich` truyền trạng thái thị trường; scanner không gọi mạng khi dùng token test.
- Replay theo xu hướng, kể cả khi xu hướng đổi giữa lệnh.
- `resimulate_exits`; `evaluate_policy` báo NAV và thời gian giữ.

Toàn bộ suite: `python -m pytest` 245/245 pass.
