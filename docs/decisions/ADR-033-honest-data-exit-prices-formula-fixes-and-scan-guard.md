# ADR-033: Dữ liệu trung thực, giá thoát lệnh thật, sửa công thức F-3..F-10 & cổng giờ quét

- **Trạng thái:** Accepted (2026-12-07)
- **Phạm vi:** `src/collector/fialda_scanner.py`, `src/collector/vn_market_client.py`, `src/hud/terminal.py`, `src/risk_engine/{signal_tracker,trailing_stop,position_sizer,liquidity_sizer}.py`, `src/microstructure_engine/volume_profile.py`, `src/backtesting/{historical_data,walk_forward}.py`, `scripts/evaluate_system_and_ml.py`, `.github/workflows/*.yml`
- **Liên quan:** ADR-032 (cổng T+2.5). Đợt 2 của rà soát chủ dự án ngày 07/12/2026. **Không** gồm các hạng mục bảo mật (để riêng theo yêu cầu chủ dự án).

## Bối cảnh

Rà soát code, công thức và API phát hiện các lỗi khiến dashboard/báo cáo hiển thị số liệu không có thật hoặc sai công thức:

1. **Dữ liệu mẫu (mock) lọt vào production:** mất đăng nhập Fialda thì dashboard hiện "Top 20" mẫu, tin tức/sự kiện/BCTC mẫu (bịa); API chỉ số lỗi thì VN30 = 1850, VN-Index = 1740, VN30F1M = VN30 (Basis luôn = 0, "Cân bằng").
2. **Backtest tổng hợp được trình bày như kiểm định thật:** `WalkForwardCoordinator()` mặc định chạy dữ liệu sinh ngẫu nhiên, báo cáo ghi "ĐÃ ĐỦ ĐIỀU KIỆN & VƯỢT CHUẨN" cùng các con số viết cứng (79 vị thế, 39 STOP_LOSS…).
3. **Giá thoát lệnh không được ghi:** lệnh cắt lỗ do đáy trong phiên vẫn hiển thị lãi theo giá đóng (VD +1.3%).
4. **Công thức:** R:R luôn = 2.5 (F-3); "Volume Profile" dồn KL cả ngày vào 1 giá (F-4); nến hôm nay chưa đóng làm lệch ATR/ADTV/VP (F-5); không có trạng thái dòng tiền trung tính (F-6); thiếu rating vẫn được cộng điểm (F-7); P/E luôn = 0; ép mua tối thiểu 100 cp vượt ngân sách rủi ro (F-9); 2 ngưỡng đổi đơn vị giá khác nhau (F-10); nhãn "QUÁ HẠN T+N" đếm ngày lịch.
5. **Vận hành:** quét lúc 01:00 / 03:40 Thứ Bảy (trigger `push` khi merge code + trigger ngoài); bước `git pull --rebase` luôn lỗi do còn thay đổi chưa stage (bị `|| true` che), sổ cái có thể bị ghi đè khi 2 lần quét nối nhau; phiên TOP 0 không có log lý do.

## Quyết định

### 1. Không bịa dữ liệu
- Dữ liệu mẫu chỉ trả về khi token là token giả lập của bộ test (`FialdaScanner._is_dummy_test_token()`). Không có token / API lỗi → danh sách rỗng, dashboard hiển thị trống / N/A.
- `VNMarketClient.get_spot_and_derivatives_prices()` trả `0.0` cho nguồn lỗi; HUD hiển thị Basis "N/A" với trạng thái `DATA_UNAVAILABLE` (màu cảnh báo), không suy diễn "Cân bằng".
- Bảng CAMEL ghi rõ là **dữ liệu tham chiếu tĩnh** nhập tay; chỉ Giá, P/E, P/B đồng bộ live.
- `fetch_real_historical_market_data_2024_2026(use_mock_fallback=False)` mặc định: tải dữ liệu thật lỗi thì báo lỗi, không lặng lẽ thay bằng dữ liệu tổng hợp.
- `WalkForwardCoordinator` ghi `data_source` (`SYNTHETIC_BENCHMARK` / `PROVIDED`); báo cáo `reports/system_and_ml_evaluation.md` gắn cảnh báo dữ liệu tổng hợp và lấy mọi con số sổ cái từ dữ liệu thực.
- `terminal.py`: khi caller truyền `active_signals` tường minh, không trộn kho lưu trữ thật từ `data/`.

### 2. Giá thoát lệnh & scorecard
- Trường mới `ActiveSignal.exit_price`, `realized_pnl_pct`, ghi tại thời điểm đóng:
  - `STOPPED_OUT`: `min(Stop, thị giá)` — khớp tại Stop, hoặc thấp hơn nếu giá đã dưới Stop (gap / hàng về khi đã thủng).
  - `TP2_REACHED`: giá TP2. `TIME_OUT`: thị giá.
  - `pnl_pct` của lệnh đã đóng = `realized_pnl_pct`. Chưa tính phần chốt 50% tại TP1 (ghi chú cho đợt sau).
- `advisory_scorecard.md`: tách bảng "Lệnh vừa đóng" (giá thoát, lãi/lỗ thực hiện) khỏi bảng vị thế đang mở.
- Nhãn "QUÁ HẠN T+N" và các badge công khai dùng **số phiên giao dịch** (`trading_days`), không dùng ngày lịch. Badge mới `⏱️ ĐÃ TẤT TOÁN HẾT HẠN` cho `TIME_OUT`.

### 3. Công thức
- **F-3:** Net R:R = `(TP2 − entry − phí) / (R + phí)` (phí ở cả hai phía). Với R = 4.5%, phí 0.4% → ≈ 2.30.
- **F-4:** `compute_volume_profile_from_bars(highs, lows, volumes)` trải KL mỗi phiên đều trên dải [Low, High], tỷ lệ với phần giao với từng bin.
- **F-5:** `_drop_unclosed_today_bar`: trước 15:00, nến của hôm nay (xác định qua mảng thời gian `t` của Entrade) bị loại khỏi ATR14, ADTV20, Volume Profile, swing low; `close_pos_in_range` vẫn dùng nến hôm nay.
- **F-6:** Trạng thái `TRUNG_TINH` (⚪ DÒNG TIỀN TRUNG TÍNH) khi ngoại mua/bán trong (−1.0, +0.5] tỷ và không có phân phối D/E.
- **F-7:** Thiếu `rS1M` / `compositeRating` / `accDissRating` → vẫn dùng giá trị trung lập 50/50/C cho các cổng lọc (bảo thủ) nhưng **không cộng điểm** xếp hạng; catalyst ghi "IBD=N/A … ⚠️ Thiếu rating Fialda".
- **P/E T0:** API không trả P/E → tự tính `giá (đồng) / EPS TTM (đồng)` khi EPS > 0.
- **F-9:** Bỏ `max(shares_by_risk, 100)`; ngân sách rủi ro không đủ 1 lô 100 cp → không mở vị thế, kèm cảnh báo.
- **F-10:** Ngưỡng đổi đơn vị duy nhất `PRICE_THOUSAND_UNIT_THRESHOLD = 1000` trong `normalize_price_vnd`, dùng chung cho `position_sizer`.

### 4. Vận hành
- `scan_window_status(now)`: chỉ quét ngày giao dịch, 08:45–20:00 giờ VN. Ngoài khung → thoát 0 và ghi `skipped=true` vào `$GITHUB_OUTPUT`; `--force` để chạy tay ngoài giờ (`workflow_dispatch` có input `force`).
- Workflow quét: bỏ trigger `push`; checkout `ref: main` (đầu nhánh khi job chạy); commit sổ cái **trước** khi deploy; push thử lại tối đa 3 lần với `git pull --rebase --autostash`; không commit `exports/*.html` vào main; các bước sau bị bỏ qua khi phiên quét bị chặn.
- Mỗi phiên quét in số mã bị loại theo từng lý do (`thanh_khoan_duoi_15ty`, `keo_xa_poc`, …) và lưu ở `FialdaScanner.last_reject_reasons`.
- CI thêm bước kiểm tra cú pháp `python -m compileall -q src scripts tests`.

## Hệ quả
- ✅ Không còn số liệu bịa trên dashboard/báo cáo; người xem phân biệt được "không có dữ liệu" với "dữ liệu bằng 0".
- ✅ Lãi/lỗ lệnh đã đóng phản ánh giá thoát thực tế; scorecard không lẫn lệnh đã đóng.
- ⚠️ Khi Fialda lỗi, dashboard có thể trống nhiều mục — đây là hành vi mong muốn.
- ⚠️ Số mã lọt TOP có thể thay đổi do Volume Profile, R:R, trạng thái dòng tiền và điểm thiếu rating được tính lại.
- ⚠️ Dữ liệu lịch sử **không bị sửa** (bản ghi cũ có `exit_price = 0.0`).
- ⚠️ Lịch nghỉ Tết Âm lịch / Giỗ Tổ chưa có trong `_VN_FIXED_HOLIDAYS`: HOSE chưa công bố lịch nghỉ Tết 2027 (lịch nghỉ hành chính dự kiến 04–10/02/2027). Cần bổ sung khi có thông báo chính thức, nếu không `trading_days` sẽ đếm thừa các ngày nghỉ Tết.
- ⚠️ Chưa thêm lint `ruff` vào CI vì chưa kiểm chứng được trên toàn bộ codebase; tạm dùng `compileall`.

## Kiểm thử
- `tests/test_exit_price_and_scorecard.py` (6 test), `tests/test_formula_fixes_batch2.py` (13 test), thêm test Net R:R trong `tests/test_trailing_stop.py`, test dữ liệu mẫu chỉ ở chế độ token test trong `tests/test_news_and_statements.py`.
- Sửa `test_empty_active_positions_graceful_display` (trước đây fail vì đọc dữ liệu thật).
