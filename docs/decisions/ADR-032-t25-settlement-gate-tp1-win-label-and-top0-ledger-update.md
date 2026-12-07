# ADR-032: Cổng thanh toán T+2.5 cho lệnh thoát, nhãn thắng theo TP1 & cập nhật sổ cái khi quét ra TOP 0

- **Trạng thái:** Accepted (2026-12-07)
- **Phạm vi:** `src/risk_engine/signal_tracker.py`, `src/collector/fialda_scanner.py`
- **Liên quan:** ADR-019 (nhãn ML v2), ADR-024 (True Low Stop Loss & Time-Stop) — ADR này **thay thế một phần** ADR-024 và ADR-019.

## Bối cảnh

Rà soát dữ liệu sổ cái production (`data/signal_history_ml.jsonl`, 95 lệnh đã đóng tới 05/12/2026) phát hiện 3 lỗi nghiệp vụ:

1. **Vi phạm T+2.5:** Sổ cái đóng lệnh `STOPPED_OUT` ngay T0/T+1 (HII −17.07%, PNJ −9.51%, BVS −5.73% đóng ở T+1) khi nhà đầu tư chưa có hàng để bán. Luật bất biến #3 trong `AGENTS.md` cấm mô hình hóa cắt lỗ trước khi hàng về. Ngoài ra `adjLow5DCandle` (đáy 5 phiên) được dùng từ T+1, nên đáy **trước T0** cũng có thể kích hoạt cắt lỗ.
2. **Nhãn thắng sai ngưỡng (F-2):** `target_win_binary = 1` và nhãn `WIN_TP1` khi hết hạn được gán khi MFE ≥ +5.0%, trong khi TP1 thực tế ≥ +7.15% (1.5 × SL tối thiểu 4.5% + phí 0.4%). Lệnh chưa từng chạm TP1 vẫn bị tính là thắng → nhiễu nhãn ML.
3. **Sổ cái đóng băng khi TOP 0 (F-1):** Toàn bộ khối cập nhật giá vị thế đang mở nằm trong `if record_history and top_final:`. Phiên quét không có mã đạt chuẩn (đã xảy ra 2 lần sáng 07/12/2026) thì NAB/VPL/BAF/GMD/CTR không được cập nhật giá và không được xét SL/TP.

## Quyết định

### 1. Cổng thanh toán T+2.5
- Hàm mới `is_t25_settled(trading_days, now_dt)`: hàng khả dụng khi `trading_days >= 3`, hoặc `trading_days == 2` và thời điểm ≥ **13:00** (phiên chiều T+2).
- `evaluate_status_and_advice(..., t25_settled=...)`: khi hàng **chưa về**:
  - Thủng SL → giữ `ACTIVE`, quyền mua `EXTENDED_NO_CHASING`, lời khuyên "⏳ THỦNG CẮT LỖ TRONG VÙNG ĐÓNG BĂNG T+2.5 … đặt lệnh bán ngay phiên chiều T+2 nếu giá vẫn dưới SL". **Không đóng lệnh.**
  - Chạm TP2 → giữ mở với trạng thái `TP1_REACHED`, dời SL về hòa vốn; chỉ chốt `TP2_REACHED` khi hàng đã về.
  - Chạm TP1 → như cũ, kèm ghi chú phải chờ hàng về mới chốt được 50%.
  - Nếu không truyền `t25_settled`, giá trị được suy ra là `trading_days >= 2` (tương thích ngược cho các lời gọi trực tiếp không có giờ).
- Trường mới `ActiveSignal.min_price_since_settled`: đáy thấp nhất **kể từ khi hàng về**. Chỉ đáy này (thay cho `min_price_reached` toàn chu kỳ) được dùng để xét True-Low Stop Loss. Riêng phiên T+2 chỉ dùng thị giá hiện tại, vì đáy ngày có thể hình thành buổi sáng khi hàng chưa về.
- `min_price_reached` / `mae_pct` vẫn ghi nhận đáy toàn chu kỳ cho mục đích ML.
- Scanner chỉ truyền đáy phiên hôm nay (`lowPrice`) vào `live_lows`; bỏ `adjLow5DCandle`.

### 2. Nhãn thắng theo TP1
- `target_win_binary = 1` khi `max_price_reached >= tp1` trước khi vị thế bị đóng do cắt lỗ (latch, không bao giờ hạ về 0).
- Hết hạn (`TIME_OUT` / quá `MAX_HOLDING_DAYS`): nhãn là `WIN_TP1` chỉ khi đã chạm TP1, ngược lại `TIME_OUT`.
- Bỏ điều kiện `cur_min > initial_stop_loss`: nếu giá thủng SL trong vùng đóng băng nhưng hồi lại trước khi hàng về, nhà đầu tư vẫn đang nắm giữ hợp lệ.

### 3. Cập nhật sổ cái khi TOP 0
- Tách khối cập nhật sổ cái thành `if record_history:` (luôn chạy). Snapshot xếp hạng vẫn chỉ ghi khi có `top_final`.
- Lỗi khi cập nhật sổ cái được in ra log thay vì bị nuốt im lặng.

## Hệ quả

- ✅ Sổ cái phản ánh đúng khả năng thực thi của nhà đầu tư nhỏ lẻ theo chu kỳ T+2.5, khớp với engine backtest (vốn đã chặn bán trước `settle_day_index`).
- ✅ Nhãn ML nhất quán với mục tiêu TP1 hiển thị trên dashboard.
- ✅ Vị thế mở được theo dõi mọi phiên quét, kể cả khi không có mã mới.
- ⚠️ **Dữ liệu lịch sử không bị sửa lại.** Các bản ghi đã đóng trước ADR-032 giữ nguyên nhãn cũ (Terminal Latch). Muốn gán lại nhãn cho dữ liệu cũ cần kế hoạch riêng (sao lưu, BA duyệt) theo nguyên tắc "đụng dữ liệu".
- ⚠️ Nếu một ngày giao dịch không có lần quét nào sau khi hàng về, đáy của ngày đó sẽ không được ghi vào `min_price_since_settled` (đánh đổi để loại bỏ cắt lỗ giả từ đáy 5 phiên).
- ⚠️ Tín hiệu phát sinh sau giờ đóng cửa vẫn được tính T0 là ngày phát sinh (chưa xử lý trong ADR này).

## Kiểm thử
- `tests/test_t25_gate_and_win_labels.py` (8 test mới, gồm ca HII/PNJ, chạm TP2 khi chưa có hàng, TIME_OUT với MFE +6% < TP1, và quét TOP 0).
- Cập nhật `tests/test_signal_tracker.py` và `tests/test_new_buy_gates_and_ml_ledger.py`: chuyển các sự kiện cắt lỗ từ T0/T+1 sang chiều T+2, và nhãn thắng sang TP1.
