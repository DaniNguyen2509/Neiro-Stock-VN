# ADR-040: Khép lại đợt rà soát 07/12/2026 — tách scanner & bỏ HTML dashboard khỏi `main`

- **Trạng thái:** Proposed (2026-12-07). Chờ chủ dự án duyệt "ok merge".
- **Phạm vi:** `src/collector/{fialda_scanner,scan_guard,scan_report}.py`, `.gitignore`, `exports/index.html`, `exports/404.html`, tài liệu.
- **Liên quan:** ADR-032 → ADR-039 (các đợt sửa theo biên bản rà soát), ADR-033 (workflow không commit HTML vào `main`).

## Bối cảnh

Đã đối chiếu từng mục của biên bản rà soát chủ dự án ngày 07/12/2026 với `main` sau PR #14:

| Nhóm | Mục | Xử lý tại |
| :--- | :--- | :--- |
| P0 | P0-1 log thông tin đăng nhập | ADR-034 |
| P0 | P0-2 backtest dữ liệu giả, P0-4 dữ liệu mẫu trên production | ADR-033 |
| P0 | P0-3 kỳ vọng âm | ADR-036, ADR-039 |
| P1 | P1-1, P1-3 cổng T+2.5 | ADR-032 |
| P1 | P1-2, P1-4, P1-5, P1-7, P1-8, P1-10 | ADR-033 |
| P1 | P1-6 quét trùng | ADR-038 |
| P1 | P1-9 lịch nghỉ lễ | ADR-034 |
| Công thức | F-1, F-2 | ADR-032 |
| Công thức | F-3 → F-7, F-9, F-10 | ADR-033 |
| Công thức | F-8 | ADR-037 |
| Công thức | F-11 | ADR-036 |
| P2 | Worker không xác thực, Node 20 | ADR-034 |
| P2 | Escape HTML | ADR-034, PR #12 |
| P2 | Ruff | PR #9 |
| P3 | Nhánh `PYTEST_CURRENT_TEST` | PR #10 |
| P3 | `except Exception: pass` | ADR-034 |
| P3 | Trùng số ADR-016 | PR #11 |

Còn lại hai việc làm được bằng code:

1. **P3 — `fialda_scanner.py` quá lớn** (2.673 dòng). File trộn API client, chiến lược chọn mã, cổng giờ quét / chống trùng và định dạng báo cáo.
2. **P2 — HTML dashboard vẫn nằm trong git của `main`.** Từ ADR-033 workflow đã ngừng commit, nhưng `exports/index.html` và `exports/404.html` (~640 KB mỗi file) vẫn được theo dõi dưới dạng bản cũ, và `.gitignore` còn dòng `!exports/index.html`. Mỗi lần chạy local sẽ sinh diff 640 KB, dễ bị commit nhầm.

## Phương án — tách scanner

| # | Phương án | Rủi ro hành vi | Tương thích test/patch | Giảm kích thước | Công sức | Điểm |
| :--- | :--- | :---: | :---: | :---: | :---: | ---: |
| S1 | Giữ nguyên | 10 | 10 | 0 | 10 | 60 |
| S2 | Chỉ thêm chú thích phân vùng | 10 | 10 | 0 | 9 | 62 |
| **S3** | **Tách các hàm thuần (cổng giờ/chống trùng, định dạng báo cáo) sang module riêng, re-export tên cũ** | **10** | **10** | **5** | **9** | **92** |
| S4 | S3 + tách luôn chiến lược (`enrich…`, `retain…`, `FialdaCandidate`) | 7 | 5 | 8 | 6 | 70 |
| S5 | Chuyển thành package `collector/fialda/` (`client`, `strategy`, `report`) | 6 | 4 | 9 | 4 | 63 |
| S6 | Viết lại theo dependency injection | 4 | 3 | 9 | 2 | 50 |

Trọng số: rủi ro 35%, tương thích 30%, giảm kích thước 15%, công sức 20%, quy về thang 100.

S4–S6 bị loại vì nhiều test đang patch `fialda_scanner.SignalTracker` / `RankingHistoryTracker`. Chuyển hàm chiến lược sang module khác thì các patch đó mất tác dụng một cách im lặng: test vẫn pass nhưng kiểm sai luồng, đúng lỗi mà P3 cảnh báo.

## Phương án — HTML trong `main`

| # | Phương án | Điểm |
| :--- | :--- | ---: |
| E1 | Giữ nguyên | 40 |
| **E2** | **`git rm --cached` + `.gitignore` (lịch sử giữ nguyên)** | **95** |
| E3 | E2 + viết lại lịch sử (`git filter-repo`) để thu nhỏ `.git` 6,4 MB | 55 |

E3 cần force-push `main` và làm hỏng mọi bản clone. Lợi ích không đáng: `.git` chỉ 6,4 MB và ngừng phình từ ADR-033.

## Quyết định

- **S3:**
  - `src/collector/scan_guard.py` chứa `scan_window_status`, `recent_scan_status`, `record_scan_start`, `should_run_scan` và các hằng số đi kèm.
  - `src/collector/scan_report.py` chứa `format_top_5_report`, `format_top_5_markdown`, `format_scan_title`, `split_buy_and_watchlist_counts`.
  - `fialda_scanner.py` re-export các tên này, nên `from src.collector.fialda_scanner import …` cũ vẫn chạy.
  - Hai module mới không import `fialda_scanner` lúc chạy (chỉ khi type-check), nên không có import vòng.
- **E2:** bỏ theo dõi `exports/index.html` và `exports/404.html`, thêm cả hai vào `.gitignore`. GitHub Pages vẫn phục vụ từ nhánh `gh-pages`; đã xác minh qua API `source.branch = gh-pages`.
- **ADR-038 và ADR-039 → Accepted:** chủ dự án đã duyệt "ok merge" (PR #13, #14).

## Hệ quả

- `fialda_scanner.py` giảm từ 2.673 xuống 2.352 dòng. Không đổi logic hay đầu ra: hàm được di chuyển nguyên văn.
- Phần tách tiếp (chiến lược, `terminal.py` 1.826 dòng HTML inline) **không làm trong đợt này**. Muốn tách an toàn phải sửa đích patch của test trước; chưa có lợi ích về hành vi.

## Kiểm thử

- Toàn bộ bộ test hiện có pass, không sửa test nào. Đây chính là phép kiểm re-export: các test vẫn import từ `fialda_scanner`.
- Ruff với bộ luật cố định sạch.
- `fialda_scanner.format_top_5_markdown is scan_report.format_top_5_markdown` và tương tự với `should_run_scan`.

## Việc chủ dự án phải tự làm (không làm được bằng code)

1. Đổi mật khẩu Fialda, cập nhật secret `FIALDA_PASSWORD` (ADR-034).
2. Xóa log các lần chạy Actions cũ có chứa ký tự đăng nhập, hoặc chuyển repo sang private.
3. Nếu muốn có thêm nguồn kích hoạt, deploy lại Cloudflare Worker. Sau ADR-038 việc này không còn gây quét trùng.
4. Liên hệ GitHub Support nếu muốn xóa hẳn commit `docs/reviews/…` trong lịch sử force-push của PR #11.
