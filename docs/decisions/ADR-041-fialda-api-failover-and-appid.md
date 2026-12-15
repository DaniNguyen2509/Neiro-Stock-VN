# ADR-041: Khắc Phục Gián Đoạn Fialda VIP API Bằng Multi-Host Failover & `appId`

## 1. Trạng Thái (Status)
Đã duyệt & Triển khai (Accepted & Implemented) — Ngày: 2026-12-15

## 2. Bối Cảnh & Nguyên Nhân Gốc (Root Cause)
- Từ 09:16 VN ngày 14/12/2026 (`02:16 UTC`), máy chủ mặc định `https://v2papi.fialda.com` (`183.81.35.177:443`) ngưng phản hồi (ConnectTimeoutError trên cổng 443), khiến `FialdaScanner.login()` thất bại hàng loạt trên GitHub Actions, `scan_top_rockets()` trả về TOP 0, và dashboard hiển thị cảnh báo:
  `⚠️ Fialda VIP gián đoạn - Đang tự động bảo vệ tín hiệu bằng nguồn dự phòng`.
- Kiểm tra thực tế hạ tầng Fialda ngày 15/12/2026 cho thấy:
  - `v2papi.fialda.com` và `api.fialda.com` (`183.81.35.177`) timeout cổng 443.
  - `fwtapi1.fialda.com` / `fwtapi2.fialda.com` trả về IIS 404.
  - Hai máy chủ WebTerminal backend **`https://fwtapi3.fialda.com`** (`183.81.35.169`) và **`https://fwtapi4.fialda.com`** (`183.81.35.170`) hoạt động bình thường toàn bộ các endpoint dữ liệu (`GetIndexData`, `GetMarketTopSymbols`, `GetTinHieuChoMuaNew`, `GetTinHieuDotBienGiaTri`, `GetRRGData`, `GetExpertAZ`, `GetExpertRating`, `GetTuDoanhV2`, `GetStockInfos`, `GetOHLC`, `GetFinancialHighlights`, `GetCompanyNews`, `GetUpcomingEvents`, `GetFS_IncomeStatement_*`).
  - Tuy nhiên `fwtapi3` và `fwtapi4` yêu cầu trường `"appId": "F7335346-0CB8-49A1-B9CB-A59504CBEF14"` trong payload của `POST /api/TokenAuth/Authenticate` (thiếu `appId` sẽ trả HTTP 500).

## 3. Quyết Định Kiến Trúc (Decision)
1. **Cập nhật host chính & chuỗi failover tự động trong `FialdaScanner` (`src/collector/fialda_scanner.py`):**
   - `BASE_URL = "https://fwtapi3.fialda.com"`.
   - `FALLBACK_BASE_URLS = ("https://fwtapi3.fialda.com", "https://fwtapi4.fialda.com", "https://v2papi.fialda.com")`.
   - Hỗ trợ ghi đè tùy chọn qua biến môi trường `FIALDA_API_URL` và `FIALDA_APP_ID`.
2. **Gửi `appId` chuẩn WebTerminal trong `login()` và chuyển host khi kết nối thành công:**
   - Khi `login()` nhận được `accessToken` từ bất kỳ host nào trong `_candidate_base_urls()`, cập nhật `self.BASE_URL` sang host đó để toàn bộ các request dữ liệu phía sau dùng đúng máy chủ đang sống.
   - Nếu gặp `HTTP 401/403` (sai thông tin tài khoản), dừng ngay lập tức thay vì thử lặp qua các mirror còn lại.
3. **Kiểm thử hồi quy (`tests/test_fialda_scanner.py`):**
   - Kiểm tra failover từ host lỗi sang mirror dự phòng, kiểm tra gửi `appId`, kiểm tra dừng ngay khi `401`, và trả `False` an toàn khi toàn bộ host gián đoạn.

## 4. Hệ Quả (Consequences)
- Khôi phục 100% luồng dữ liệu Fialda VIP Real-time trên cả local và GitHub Actions mà không cần sửa workflow hay secrets.
- Giảm thiểu rủi ro gián đoạn đơn điểm (SPOF) khi Fialda luân chuyển hoặc bảo trì một cụm máy chủ API.
