# ADR-038: Mỗi khung chỉ quét một lần dù có nhiều nguồn kích hoạt (P1-6)

- **Trạng thái:** Accepted (2026-12-07) — chủ dự án duyệt "ok merge", triển khai qua PR #13
- **Phạm vi:** `src/collector/fialda_scanner.py` (`recent_scan_status`, `record_scan_start`, `should_run_scan`, `__main__`), `.github/workflows/scanner_and_pages.yml`, file trạng thái mới `data/last_scan.json`.
- **Liên quan:**
  - Bổ sung ADR-016 (External Cron) và ADR-033 (cổng giờ quét, bỏ trigger `push`).
  - Không đổi chiến lược, sổ cái, nhãn TP1/T+2.5 (ADR-032), cổng lọc (ADR-035), time-stop (ADR-036).

## 1. Bối cảnh

Audit P1-6 nêu: "Hai nguồn trigger chồng nhau (GitHub schedule + dispatch ngoài mỗi :15/:45)". Trigger `push` đã bỏ ở ADR-033; hai nguồn còn lại vẫn chạy song song.

Lịch sử chạy thật của `scanner_and_pages.yml` (659 lần, 24/10 → 07/12/2026) cho thấy:
- **Nguồn ngoài:** sự kiện `workflow_dispatch`, đều đặn lúc :15/:45, từ 09:15 đến 19:45 giờ VN.
- **GitHub schedule:** trễ từ vài phút đến 8 giờ. Ví dụ các lần schedule của ngày 04/12 chạy lúc 23:55 (04/12), rồi 02:25 và 03:40 (05/12) giờ VN.
- **Quét trùng cách nhau vài phút.** Ví dụ ngày 04/12:
  - nguồn ngoài 13:45:35, rồi schedule 13:47:41;
  - schedule 10:14:44, rồi nguồn ngoài 10:15:34 (lần sau báo lỗi).

  Quét trùng làm ghi 2 snapshot vào `ranking_history` và làm nhiễu "Kỳ trước" và ΔRank.
- **Cloudflare Worker** (`repository_dispatch` lúc :18/:48) hiện **không** chạy: không có lần chạy `repository_dispatch` nào. Nhưng việc "redeploy Worker" đang nằm trong danh sách việc tay của chủ dự án (ADR-034). Nếu làm, sẽ có **nguồn thứ ba** chạy cách nguồn ngoài 3 phút.

## 2. Phương pháp (dữ liệu thật)

- **Dữ liệu:** `gh run list` toàn bộ lịch sử. Mẫu đánh giá từ 10/11/2026, khi nguồn ngoài đã ổn định: **413 lần kích hoạt** (318 nguồn ngoài, 95 schedule), 20 ngày giao dịch. Bỏ các lần `push` vì trigger này đã bị gỡ.
- **Mô phỏng:**
  - Chạy tuần tự theo concurrency group; thời lượng mỗi lần lấy từ dữ liệu thật, tối đa 15 phút.
  - Áp cổng giờ ADR-033 (ngày giao dịch, 08:45–20:00), sau đó áp luật của từng phương án.
- **Chỉ số:**
  - **Quét trùng:** hai lần quét bắt đầu cách nhau < 20 phút.
  - **Độ phủ:** tỷ lệ trong 13 mốc kế hoạch mỗi ngày (09:18 … 19:08) có lần quét cách mốc ≤ 20 phút.
  - **Chịu lỗi:** độ phủ khi nguồn ngoài chết ngẫu nhiên 30% số ngày (trung bình 30 lần thử).
  - **Kịch bản Worker:** thêm nguồn thứ ba lúc +3 phút sau mỗi lần nguồn ngoài.
- **Script:** chạy ngoài repo (scratch), không ghi vào `data/`.

## 3. Thang chấm 100 điểm

| Nhóm | Tiêu chí | Điểm |
| :--- | :--- | ---: |
| A. Không quét trùng (45) | Tỷ lệ trùng trên lịch sử thật: 0% → 30, bằng mức hiện tại (5,5%) → 0 | 30 |
| | Tỷ lệ trùng khi thêm Worker: 0% → 15, ≥ 50% → 0 | 15 |
| B. Độ phủ (25) | Phủ mốc kế hoạch / phủ tốt nhất | 25 |
| C. Chịu lỗi (15) | Phủ khi nguồn ngoài chết 30% số ngày / tốt nhất | 15 |
| D. Vận hành (15) | Không cần đổi cấu hình bên ngoài GitHub | 5 |
| | Có cổng trong code, test được | 5 |
| | Không thêm file trạng thái | 5 |

Hai mục cuối của nhóm D loại trừ nhau, nên mọi phương án đều được 10/15 ở nhóm D.

## 4. Phương án và kết quả

| Phương án | Lần quét (TB/ngày) | Trùng < 20 phút | Phủ mốc | Phủ khi nguồn ngoài chết 30% | Trùng khi thêm Worker | Điểm |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| O0 hiện tại: 2 nguồn, không chống trùng | 343 (17,1) | 19 (5,5%) | 99,6% | 68,9% | 336/660 | 50,0 |
| O1 chỉ nguồn ngoài (bỏ schedule) | 318 (15,9) | 1 (0,3%) | 99,6% | 67,6% | 318/635 | 78,0 |
| O2 chỉ GitHub schedule | 25 (1,2) | 0 | **3,8%** | 3,8% | 0/25 | 56,8 |
| **O3 2 nguồn + bỏ qua nếu lần trước bắt đầu < 20 phút** | 326 (16,3) | **0** | 99,6% | 68,9% | **0/326** | **95,0** |
| O4 2 nguồn + 1 lần mỗi khung 30 phút theo đồng hồ | 326 (16,3) | 2 (0,6%) | 99,6% | 68,9% | 2/326 | 91,5 |
| O5 schedule chỉ dự phòng (bỏ nếu < 40 phút) | 329 (16,4) | 4 (1,2%) | 99,6% | 68,9% | 321/646 | 73,5 |
| O6 2 nguồn + ngưỡng 10 phút | 331 (16,6) | 7 (2,1%) | 99,6% | 68,9% | 7/331 | 82,9 |
| O7 2 nguồn + ngưỡng 25 phút | 324 (16,2) | 0 | 99,6% | 68,9% | 0/325 | 95,0 |

**Nhận xét:**
- GitHub schedule gần như vô dụng nếu đứng một mình: chỉ 25 lần rơi vào giờ quét trong 20 ngày. Tuy vậy, nó giữ thêm 1,3 điểm % độ phủ khi nguồn ngoài chết, và gây phần lớn số lần trùng hiện nay.
- Bỏ schedule (O1) hết trùng hôm nay, nhưng không chống được nguồn thứ ba nếu Worker được redeploy.
- **O3 và O7 bằng điểm.** Chọn O3 vì nó bỏ qua ít lần chạy đúng lịch :15/:45 hơn: 5 so với 7 trên 317 lần.
  - 5 lần đó đều là mốc vừa được một lần quét khác phủ cách chưa tới 20 phút, nên độ phủ không giảm (vẫn 99,6%).
  - Ngưỡng 25 phút có nguy cơ bỏ cả lần quét đúng khung khi hàng đợi GitHub làm trễ lần trước.

## 5. Quyết định

Chọn **O3**:
1. **`should_run_scan(now, force)`:**
   - `--force` (chạy tay) bỏ qua mọi cổng.
   - Nếu không, áp cổng giờ ADR-033, rồi `recent_scan_status`.
2. **`recent_scan_status`:** đọc `data/last_scan.json` (`started_at`, `trigger`). Nếu lần quét trước **bắt đầu** cách hiện tại < `MIN_SCAN_INTERVAL_MINUTES = 20`, thì bỏ qua: in lý do, ghi `skipped=true` vào `GITHUB_OUTPUT`, thoát 0, không commit, không deploy.
   - Các trường hợp luôn cho quét (không bao giờ chặn nhầm vĩnh viễn): thiếu file, file lỗi, thiếu khóa, mốc nằm ở tương lai (đồng hồ lệch).
3. **`record_scan_start`:** chỉ ghi **sau khi** quét xong. Lần quét lỗi giữa chừng không ghi, nên lần kích hoạt kế tiếp vẫn quét.
4. **Workflow:**
   - Truyền `NEIRO_SCAN_TRIGGER: ${{ github.event_name }}`.
   - Commit thêm `data/last_scan.json`.
   - `git add` từng file nếu file tồn tại. Trước đây chỉ cần 1 đường dẫn thiếu là `git add` từ chối **cả lệnh**, và lỗi bị `|| true` che đi.
5. **Giữ nguyên:**
   - Cả ba nguồn kích hoạt (làm dự phòng cho nhau).
   - Concurrency group `scanner` chạy tuần tự và checkout `main` mới nhất. Nhờ vậy lần sau luôn đọc được mốc của lần trước.

## 6. Trước / sau (cặp trùng thật ngày 04/12/2026)

| Thời điểm (VN) | Nguồn | Trước | Sau |
| :--- | :--- | :--- | :--- |
| 13:45:35 | nguồn ngoài | quét | quét |
| 13:47:41 | GitHub schedule | **quét lại** (snapshot thứ 2) | bỏ qua: `da quet luc 13:45 (2 phut truoc, nguon workflow_dispatch) < 20 phut` |

Đã chạy thử chính lệnh `python -m src.collector.fialda_scanner` trong thư mục tạm, với mốc ghi 5 phút trước. Kết quả: thoát 0, ghi `skipped=true`, không gọi API, không sinh báo cáo.

## 7. Hệ quả và giới hạn

- **File trạng thái mới** `data/last_scan.json`, khoảng 70 byte. Mỗi lần quét đã commit sổ cái nên số commit không đổi. Đây là dữ liệu vận hành thật, không phải dữ liệu mẫu (ADR-033).
- **Chạy tay muốn quét lại ngay:** dùng `workflow_dispatch` với `force = true`.
- **Quét local** (`python -m src.collector.fialda_scanner`) cũng ghi `data/last_scan.json`, với nguồn = `local`.
- **Giới hạn của mô phỏng:**
  - Chưa tính trường hợp một lần quét kéo dài hơn 20 phút. Thời lượng thật trong mẫu: trung vị 1,1 phút, lớn nhất 3,1 phút.
  - Nguồn ngoài `workflow_dispatch` được cấu hình **bên ngoài repo**, và repo không có thông tin nó là dịch vụ nào. Đề xuất chủ dự án ghi lại vào tài liệu vận hành.

## 8. Use case đã kiểm

- Là **chủ dự án**, tôi muốn GitHub schedule trễ tới sau lần quét của nguồn ngoài thì tự bỏ qua, để sổ cái không bị ghi 2 snapshot. → `test_replay_of_real_duplicate_pair_from_2026_12_04`
- Là **chủ dự án**, tôi muốn redeploy Cloudflare Worker (nguồn thứ ba) mà không làm quét gấp đôi. → `test_should_run_scan_applies_window_then_dedupe_and_force_bypasses_both`
- Là **người vận hành**, tôi muốn chạy tay với `--force` để quét lại ngay khi cần. → cùng test trên
- *Nếu file trạng thái hỏng hoặc đồng hồ lệch thì sao?* → luôn cho quét. → `test_corrupt_or_future_state_never_blocks`, `test_naive_timestamp_is_read_as_vietnam_time`
- *Nếu `data/last_scan.json` chưa tồn tại khi commit thì sao?* → các file khác vẫn được commit. → `test_workflow_commits_state_file_and_passes_trigger`

## 9. Kiểm thử

- `tests/test_scan_dedupe_p1_6.py`: 14 test.
- Toàn bộ suite: **280 passed** (07/12/2026, trên nhánh này).
