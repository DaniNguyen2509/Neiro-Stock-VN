# ADR-034: Gia cố bảo mật mức code & lịch nghỉ Tết/Quốc khánh 2027

- **Trạng thái:** Accepted (2026-12-07)
- **Phạm vi:** `src/collector/fialda_scanner.py`, `src/hud/{terminal,quant_search}.py`, `scripts/cloudflare_worker_cron.js`, `src/risk_engine/signal_tracker.py`, `.github/workflows/*.yml`
- **Liên quan:** ADR-016 (External Cron), ADR-033.

## Bối cảnh
Rà soát chủ dự án 07/12/2026 (repo **public**):
1. `FialdaScanner.login()` in độ dài và 4–6 ký tự đầu/cuối của tài khoản + 2 ký tự đầu/cuối mật khẩu ra log GitHub Actions công khai; GitHub chỉ che chuỗi secret nguyên vẹn, không che chuỗi con.
2. Tin tức / sự kiện từ Fialda chèn thẳng vào HTML trang công khai, không escape; JSON snapshot nhúng trong `<script>` có thể bị đóng thẻ sớm bằng `</script>`; ô tìm kiếm chèn chuỗi người dùng gõ vào `innerHTML`.
3. Cloudflare Worker: `GET /scan` không xác thực — ai biết URL có thể kích hoạt GitHub Actions liên tục.
4. Lỗi ghi sổ cái bị nuốt im lặng (`except Exception: pass`).
5. Actions chạy Node 20 (deprecated). Thiếu lịch nghỉ Tết Âm lịch → đếm thừa phiên giao dịch.

## Quyết định
- Xoá dòng log thông tin đăng nhập; khi đăng nhập thất bại chỉ in tên trường phản hồi, không in nội dung.
- `html.escape` cho mọi trường tin tức/sự kiện bên thứ ba trong `terminal.py`; `json.dumps(...).replace("</", "<\/")` cho snapshot nhúng; ô tìm kiếm chỉ giữ ký tự `A-Z0-9` (tối đa 10).
- Worker: `/scan` chỉ nhận `POST` kèm `Authorization: Bearer <SCAN_TRIGGER_TOKEN>` (so sánh thời gian hằng). Không cấu hình secret → endpoint tắt, chỉ còn Cron Trigger.
- Ghi log lỗi khi ghi snapshot xếp hạng / sổ cái thay vì nuốt lỗi.
- `actions/checkout@v5`, `actions/setup-python@v6` (Node 24; `peaceiris/actions-gh-pages@v4` đã dùng Node 24).
- `_VN_DATED_HOLIDAYS` theo Thông báo 11483/TB-BNV (09/10/2026): Tết Đinh Mùi 04–10/02/2027, nghỉ Quốc khánh 03/09/2027. `is_vn_trading_day()` loại các ngày này.

## Việc chủ dự án phải tự làm (không thể làm bằng code)
1. **Đổi mật khẩu tài khoản Fialda** rồi cập nhật GitHub Secret `FIALDA_PASSWORD` — các ký tự đã lộ trong log cũ không thu hồi được bằng việc sửa code.
2. Xoá log các lần chạy cũ (Actions → run → Delete logs) hoặc chuyển repo sang private.
3. Deploy lại Cloudflare Worker với mã mới; nếu cần kích hoạt tay, thêm secret `SCAN_TRIGGER_TOKEN`.

## Hệ quả
- ⚠️ Giỗ Tổ Hùng Vương 2027 và các năm sau chưa có — bổ sung khi có lịch chính thức. Sàn thường nghỉ theo lịch của Bộ Nội vụ; cần đối chiếu khi Sở GDCK công bố.
- ⚠️ Ai đang gọi `GET /scan` của Worker sẽ nhận 405/403 sau khi deploy bản mới.

## Kiểm thử
`tests/test_security_and_holidays.py` (4 test; cả 4 đều fail trên mã cũ).
