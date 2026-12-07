# ADR-035: Cổng lọc vào lệnh 2 tầng MUA / WATCHLIST — hiệu chỉnh ngưỡng theo dữ liệu thật

- **Trạng thái:** Accepted (2026-12-07) — chủ dự án duyệt "ok merge", triển khai qua PR #3
- **Phạm vi:** `src/collector/entry_gates.py` (mới), `src/collector/fialda_scanner.py`, `src/collector/ranking_history.py`, `src/hud/terminal.py`, `src/hud/quant_search.py`, `src/backtesting/gate_replay.py` (mới), `.github/workflows/scanner_and_pages.yml`
- **Liên quan:** ADR-019 (cổng mua mới), ADR-032 (T+2.5 / nhãn TP1 — **không đổi**), ADR-033 (Volume Profile High–Low, log lý do loại — **không thêm dữ liệu mẫu**)
- **Chủ dự án đã cho phép** chỉnh tham số bộ lọc (tham số chiến lược cốt lõi).

## 1. Bối cảnh

Phiên 11:52 ngày 07/12/2026 (run 47752218332): pool 62 mã → **0 ứng viên**. Lý do loại (lần gặp đầu tiên):
`phan_phoi_xa_hang=18, gay_nen_duoi_poc=14, thanh_khoan_duoi_15ty=13, penny_duoi_6k=7, keo_xa_poc=7, eps_am=2, camel_yeu=1`.
Hiệu quả live: 98 lệnh đã đóng, win rate (chạm TP1) 5.1%, PnL TB −2.07%. Mục tiêu: **có mã đều đặn VÀ chất lượng không tệ hơn**.

### 1.1. Tần suất TOP 0 thật (lịch sử `reports/latest_scan.md`, 108 lần quét trong giờ GD 20/11–07/12/2026)
| Trạng thái phiên quét | Số phiên | Tỷ lệ |
| :--- | ---: | ---: |
| TOP 0 (không có mã nào) | 24 | 22% |
| Có ≥ 1 mã **mua được** | 33 | 31% |
| Cầu chì vĩ mô bật (mọi mã "NGỪNG MUA", chỉ hiện watchlist) | 47 | 44% |

Phát hiện: phiên 13:15 cùng ngày "TOP 12" thực chất là 12 mã watchlist do **cầu chì bật** (độ rộng 29.2%); khi cầu chì **tắt** (11:52) cùng các mã hạng Acc/Dist E đó bị **loại hẳn** → TOP 0. Hành vi hiển thị bị lật qua lại theo cầu chì.

### 1.2. Snapshot pool live 07/12 13:50 (66 mã, chạy `scan_top_rockets(record_history=False)`, có lý do từng mã)
- `thanh_khoan_duoi_15ty` (15 mã): ADTV20 0.02–7.5 tỷ (TAB, HNB, YTC, VXT, NAP…) — mã rác thanh khoản, **không nên nới**.
- `keo_xa_poc` (6 mã): KLB 12.9 tỷ, còn lại EME/PCB/VGR/GDW/TNC ADTV 0.01–5.8 tỷ — cũng là mã kém thanh khoản.
- `penny_duoi_6k` (7 mã): CIP 1.6, SDY 0.7, DCR 3.7… — đúng là penny.
- `gay_nen_duoi_poc` (15 mã): **bluechip** HPG, VCB, VHM, CTG, VND, VIX, HDB, PNJ… cách POC −2.4 → −4.7 ATR (cả thị trường đang giảm); 13/15 có hạng Acc/Dist E.
- `phan_phoi_xa_hang` (7 mã): ACB, NVL, VCI, BSR, BID, VPB, HSG — hạng E, khối ngoại bán ròng 0.4–28 tỷ.

## 2. Phân tích từng cổng trên dữ liệu thật

### 2.1. Replay point-in-time 726 phiên (02/01/2024 – 04/12/2026), OHLCV Entrade thật, ~38.2k quan sát
Pool thay thế ~52.6 mã/phiên (Top 35 GTGD + đột biến giá trị + Top 25 RRG leading, tính từ OHLCV); đặc trưng chỉ dùng nến ≤ T0; giá T0 = đóng cửa; thoát lệnh theo luật production (T+2.5, True-Low SL, TP1→hòa vốn, TP2, time-stop T+7, tối đa 20 phiên, phí 0.4%).

| Nhóm (lý do loại đầu tiên) | Loại/phiên | % pool | T+3 | T+5 | T+10 | Win TP1 | SL% | PnL ròng |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Qua cổng (baseline)** | — | — | −0.05% | −0.07% | −0.08% | 16.5% | 24.5% | **−0.52%** |
| `penny_duoi_6k` (chỉ cổng này) | 0.88 | 1.7% | −2.26% | −2.78% | −3.70% | 11.8% | 39.5% | **−3.21%** ✅ cổng đúng |
| `keo_xa_poc` | 7.96 | 15.1% | +0.37% | +0.59% | +1.37% | 20.8% | 20.4% | **+0.55%** ❌ loại nhầm mã tốt hơn |
| `gay_nen_duoi_poc` (chỉ cổng này) | 4.46 | 8.5% | +0.02% | +0.15% | +0.53% | 18.2% | 31.0% | −0.28% ⚠️ SL cao |
| `thung_val` | 0.22 | 0.4% | −0.28% | −0.06% | +0.59% | 20.5% | 31.1% | +0.04% |
| `thanh_khoan_duoi_15ty` | 5.07 | 9.6% | +0.24% | +0.49% | +0.83% | 21.8% | 23.2% | +0.11% |

Phần mã **tăng thêm** khi nới riêng từng ngưỡng (so baseline; In-Sample 2024–2025 / Out-of-Sample 2026):
| Nới | IS: Win / SL / PnL | OOS: Win / SL / PnL | Kết luận |
| :--- | :--- | :--- | :--- |
| Baseline | 17.6% / 21.9% / −0.17% | 14.1% / 30.3% / −1.31% | — |
| ADTV [10, 15) tỷ | 22.8% / 15.3% / **+1.12%** | 17.8% / 21.8% / **−0.38%** | ✅ tốt hơn rõ |
| ADTV [5, 10) tỷ | 23.6% / 18.4% / +0.84% | 15.9% / 25.0% / −0.98% | Tốt hơn nhưng trượt giá/sức chứa chưa mô hình hóa → không nới |
| Trần POC (2.5, 3.0] ATR | 17.3% / 16.0% / +0.35% | 17.1% / 29.3% / −1.21% | ✅ không tệ hơn |
| Trần POC (2.5, 3.5] ATR | 17.7% / 16.6% / +0.51% | 15.5% / 29.3% / −1.32% | ≈ baseline ở OOS |
| Sàn POC [−3, −2) ATR | 20.6% / 26.3% / +0.36% | 13.3% / **36.7%** / −1.28% | ❌ SL OOS tăng 6 điểm % |
| Sàn POC [−3, −2) + đóng cửa ≥ 50% biên độ | 20.3% / 24.4% / +0.73% | 13.3% / **36.9%** / −1.28% | ❌ cho MUA; ✅ đủ làm WATCHLIST |

### 2.2. Cổng phân phối (không replay được — không có lịch sử Fialda) → dùng sổ cái thật
Chỉ tính 36 lệnh có rating thật (loại dòng mặc định A/80/100 hoặc C/50):
| Nhóm | Lệnh | Chạm TP1 | Cắt lỗ | PnL TB |
| :--- | ---: | ---: | ---: | ---: |
| Hạng E (tất cả) | 29 | 3 | 26 | −3.26% |
| Hạng E **+ khối ngoại mua ròng > 0.5 tỷ** | 9 | **0** | **9** | **−3.87%** |
| Hạng D (đều có ngoại mua ròng) | 7 | 0 | 3 | −2.03% |
| Dòng giá trị mặc định (đối chiếu) | 62 | 3 | 41 | −1.52% |

→ Phương án "phân phối chỉ chặn khi khối ngoại bán xác nhận" bị **dữ liệu thật bác bỏ**: đúng nhóm sẽ được mở thêm (E + ngoại mua) là nhóm tệ nhất. **Giữ cổng phân phối cho tín hiệu MUA.** (Mẫu nhỏ, và một phần lệnh cũ đóng theo luật trước ADR-032 — nhưng hướng kết luận nhất quán.)

## 3. Phương án, thang chấm & mô phỏng

### 3.1. Thang chấm 100 điểm (đặt trước khi chấm phương án cuối)
- **A. Chất lượng tín hiệu MUA (40):** so baseline trên replay, mỗi giai đoạn IS/OOS: PnL ròng 10 (dung sai 0.05 điểm %), Win TP1 5 (0.3), SL% 5 (0.3). Phương án nới cổng phân phối: dùng bằng chứng sổ cái (tệ hơn → 0).
- **B. Tính đều đặn (30):** số mã hiển thị trên pool live khi cầu chì tắt (≥ 5 mã = 10); MUA tăng thêm/phiên trên replay (≥ +2 = 10); MUA tăng trên pool live (≥ +3 = 5); có danh sách ở cả 2 trạng thái cầu chì (5).
- **C. Rủi ro (15):** MDD Monte Carlo toàn kỳ (30 hoán vị, danh mục 5 vị thế × 20% NAV) không tệ hơn baseline quá 1 điểm % (10); giữ cổng cứng penny/EPS/thủng VAL/thanh khoản rác/phân phối-cho-MUA (5).
- **D. Tuân thủ & minh bạch (10):** không đổi T+2.5 / nhãn TP1 (3); không ghi watchlist vào sổ cái (3); lý do hiển thị từng mã (2); quay lui không cần sửa code (2).
- **E. Độ bền (5):** IS và OOS cùng chiều (3); ≤ 2 tham số mới (2), nhiều hơn (1).

### 3.2. Kết quả (replay 2024–2026 + counterfactual trên pool live 07/12 13:50 khi cầu chì tắt)
| # | Phương án | MUA/phiên IS · OOS | Win TP1 IS · OOS | PnL ròng IS · OOS | SL% IS · OOS | MDD MC toàn kỳ | Pool live: MUA / Watch | Điểm |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: | :---: | ---: |
| O0 | Baseline ADR-033 | 34.1 · 34.0 | 17.6 · 14.1 | −0.17 · −1.31 | 21.9 · 30.3 | −57.3% | 1 / 0 | 68 |
| O1 | ADTV 15 → 10 tỷ | 35.3 · 35.3 | 17.8 · 14.3 | −0.12 · −1.27 | 21.7 · 30.0 | −50.8% | 1 / 0 | 74 |
| O2 | Trần POC 2.5 → 3.0 ATR | 36.1 · 35.4 | 17.6 · 14.3 | −0.14 · −1.30 | 21.6 · 30.3 | −50.4% | 1 / 0 | 77 |
| O3 | Sàn POC −2 → −3 ATR, VAL 1.2 → 1.8 | 36.0 · 36.9 | 17.7 · 14.2 | −0.14 · −1.30 | 22.1 · **30.8** | −50.6% | 1 / 0 | 68 |
| O4 | Sàn POC mềm + lực cầu (cho MUA) | 34.6 · 34.8 | 17.7 · 14.1 | −0.15 · −1.30 | 22.0 · 30.4 | −49.4% | 1 / 0 | 71 |
| O5 | Phân phối chỉ chặn khi ngoại bán | = O0 | sổ cái: 0/9 | sổ cái: −3.87% | sổ cái: 9/9 | — | **9** / 0 | 33 |
| O6 | Watchlist khi TOP 0 (chỉ phân phối) | = O0 | = O0 | = O0 | = O0 | −57.3% | 1 / 11 | 83 |
| O7a | Bản nháp 2 tầng (MUA cả vùng dưới nền, trần 3.5) | 39.5 · 38.7 | 17.8 · 14.3 | −0.05 · −1.28 | 21.2 · 30.0 | −47.6% | 1 / 15 | 94 |
| **O7** | **2 tầng ADR-035 (chọn)** | **37.4 · 36.8** | **17.8 · 14.4** | **−0.10 · −1.27** | **21.4 · 30.0** | **−51.2%** | **1 / 15** | **94** |
| O8 | Nới mạnh O1+O2(3.5)+O3+O5 | 40.9 · 40.8 | 17.8 · 14.3 | −0.05 · −1.27 | 21.4 · 30.4 | −51.8% | **15** / 0 | 42 |

**Vòng tinh chỉnh:** O7a và O7 cùng 94 điểm (O7a nhỉnh hơn ở PnL IS và MDD toàn kỳ, kém hơn ở PnL OOS); phân xử bằng chất lượng riêng **nhóm mã tăng thêm** so baseline ở giai đoạn OOS — O7: OOS Win 17.0% / SL 25.6% / PnL −0.81% (baseline 14.1% / 30.3% / −1.31%); O7a: 15.5% / 27.5% / −1.04%. O7a đưa vùng dưới nền vào MUA làm SL nhóm tăng thêm cao hơn → chọn **O7**, chuyển vùng dưới nền và vùng (3.0, 3.5] ATR sang WATCHLIST. O7 đạt **94/100 ≥ 90%**. Lưu ý: MDD MC riêng OOS 2026 của O7 (−44.3%) xấp xỉ baseline (−44.0%), nằm trong dung sai 1 điểm %.

O5/O8 cho nhiều mã MUA nhất trên pool live (9–15 mã) nhưng toàn bộ là mã hạng E — đúng nhóm sổ cái ghi nhận 0% thắng, 100% cắt lỗ → loại.

## 4. Quyết định

### 4.1. Bộ ngưỡng ADR-035 (`ADAPTIVE_ADR035_POLICY`)
| Cổng | ADR-033 | ADR-035 | Tầng |
| :--- | :--- | :--- | :--- |
| EPS TTM < 0 | loại | loại | cứng |
| Penny < 6,000đ (trừ A/B + IBD ≥ 70) | loại | loại | cứng |
| CAMEL < 50 (trừ chân sóng A/B + IBD ≥ 75) | loại | loại | cứng |
| ADTV20 | < 15 tỷ loại | **< 10 tỷ loại** | cứng |
| Thủng VAL − 1.2 ATR | loại | loại | cứng |
| Giá − POC > +N ATR | > 2.5 loại | **(3.0, 3.5] → WATCHLIST; > 3.5 loại** | mềm |
| Giá − POC < −N ATR | < −2.0 loại | **[−3.0, −2.0) và đóng cửa ≥ 50% biên độ → WATCHLIST; còn lại loại** | mềm |
| Phân phối (E, hoặc D/E + NGUY HIỂM XẢ) | loại; chỉ watchlist khi cầu chì bật & ADTV ≥ 25 tỷ | **WATCHLIST cả khi cầu chì tắt** (giá ≥ 10, ngoại bán ≤ 10 tỷ, IBD ≥ 60 hoặc RRG r ≥ 99.5); không đủ → loại. **Không bao giờ thành MUA.** | mềm |

### 4.2. Hành vi
- Một hàm thuần `evaluate_entry_gates(GateInput, policy) -> GateDecision(tier, reason)` dùng chung cho scanner và replay.
- Danh sách hiển thị: **mã MUA xếp trước**, thiếu chỗ (< `top_n`) thì lấp bằng WATCHLIST (xếp theo điểm), không trộn thứ hạng giữa 2 tầng.
- WATCHLIST: `is_watchlist_only = True`, `watchlist_reason`, `buy_permission = EXTENDED_NO_CHASING`, badge `⛔ WATCHLIST QUAN SÁT: <lý do> (CHƯA ĐỦ ĐIỂM MUA)`; **không ghi sổ cái tín hiệu** (giữ nguyên chặn ở `SignalTracker.update_signals`).
- Tiêu đề báo cáo/dashboard tách 2 tầng: `TOP n SIÊU CỔ PHIẾU + m MÃ WATCHLIST QUAN SÁT` hoặc `KHÔNG CÓ MÃ ĐỦ CHUẨN MUA — m MÃ WATCHLIST`.
- Log mỗi phiên: `Cong loc ADR-035: Pool N ma -> a ma MUA, b ma WATCHLIST. Ly do loai: … | Ly do watchlist: …`; `FialdaScanner.last_reject_details` / `last_watchlist_details` lưu lý do theo từng mã. Mã lý do thanh khoản ghi kèm ngưỡng (`thanh_khoan_duoi_10ty`).
- `ranking_history.jsonl` thêm trường `watchlist` (bổ sung, tương thích ngược).
- Ô tra cứu nhanh (ADR-021, `quant_search.py`): cảnh báo "thanh khoản thấp" dùng chung ngưỡng MUA của policy đang chạy (10 tỷ) để không mâu thuẫn với bảng Top.
- **Quay lui không sửa code:** Repository variable `NEIRO_ENTRY_GATE_POLICY=legacy` → bộ ngưỡng ADR-033 (hành vi lọc như cũ; khác duy nhất: mã MUA luôn xếp trước watchlist).
- Công cụ tái lập: `python -m src.backtesting.gate_replay --real-data` (chỉ dữ liệu thật; không có chế độ tổng hợp).

## 5. Số liệu trước / sau (công cụ production `gate_replay`, 726 phiên thật)
| Giai đoạn | Bộ ngưỡng | MUA/phiên | WATCH/phiên | Win TP1 | PnL ròng | SL% | MDD MC | T+3 / T+5 / T+10 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| IS 2024–25 | ADR-033 | 34.16 | 0.00 | 17.5% | −0.18% | 22.0% | −37.7% | +0.05 / +0.12 / +0.39% |
| IS 2024–25 | **ADR-035** | **37.52** | 2.10 | **17.7%** | **−0.11%** | **21.4%** | **−33.2%** | +0.08 / +0.17 / +0.47% |
| OOS 2026 | ADR-033 | 34.12 | 0.00 | 14.2% | −1.31% | 30.5% | −41.4% | −0.28 / −0.49 / −1.16% |
| OOS 2026 | **ADR-035** | **37.00** | 1.87 | **14.4%** | **−1.27%** | **30.1%** | **−38.6%** | −0.26 / −0.46 / −1.09% |
| Toàn kỳ | ADR-033 | 34.15 | 0.00 | 16.5% | −0.53% | 24.6% | −57.5% | −0.05 / −0.07 / −0.08% |
| Toàn kỳ | **ADR-035** | **37.36** | 2.03 | **16.7%** | **−0.47%** | **24.1%** | **−49.5%** | −0.03 / −0.02 / −0.00% |

Sản phẩm mẫu thật (Fialda live 07/12/2026 14:12, cầu chì bật, độ rộng 32.9%): ADR-035 → **1 MUA (KBC) + 14 WATCHLIST** (11 phân phối; SZC, CTG, HPG dưới nền có lực cầu). ADR-033 → 1 MUA + 11 watchlist (khi cầu chì tắt như 11:52: TOP 0).

## 6. Hệ quả
- ✅ Không còn phiên "trống trơn" khi pool có mã thanh khoản chỉ vướng cổng mềm; trader thấy lý do cụ thể từng mã.
- ✅ Tín hiệu MUA thêm ~+3 mã/phiên trên pool thay thế, chất lượng không tệ hơn ở mọi chỉ số, cả IS lẫn OOS.
- ✅ Sổ cái / nhãn ML không bị lẫn watchlist; luật T+2.5, nhãn TP1, dữ liệu lịch sử **không đổi**.
- ⚠️ **Trên pool thật hiện tại số mã MUA hầu như không tăng** (pool live 07/12: 1 → 1) vì nút thắt là cổng phân phối + cầu chì — và dữ liệu thật không ủng hộ nới hai cổng đó. Tính "đều đặn" đến từ tầng WATCHLIST.
- ⚠️ **Kỳ vọng nền âm:** ngay cả baseline replay có PnL ròng −0.53%/lệnh (−1.31% năm 2026); `walk_forward --real-data` (engine MA20, không mô hình hóa các cổng) cho −55.5% / MDD 59.6% trong 3 năm. Nới hay siết bộ lọc **không sửa được** vấn đề này — cần nghiên cứu riêng về tín hiệu vào lệnh / khung thoát lệnh.
- ⚠️ Gợi ý nghiên cứu tiếp (chưa làm trong ADR này): replay cho thấy phiên có độ rộng < 25% (độ rộng proxy tính trong vũ trụ replay, không phải số liệu Fialda) có kết quả **tốt nhất** (IS +0.33%, OOS +0.01%) trong khi vùng 25–50% tệ nhất — thiết kế cầu chì vĩ mô đáng được kiểm định lại.
- ⚠️ Giới hạn replay: pool thay thế (không có lịch sử Fialda), giá T0 = đóng cửa, nến ngày (không mô phỏng được thứ tự trong phiên), không mô hình hóa trượt giá. `ranking_history.jsonl` giới hạn 500 dòng nên cờ `watchlist` chỉ giữ vài ngày — muốn đo watchlist dài hạn cần kho lưu riêng.

## 7. Kiểm thử
- `tests/test_entry_gates_adr035.py` (29 test): biên từng ngưỡng (ADTV 9.99/10, POC 3.0/3.2/3.6, −2.0/−2.5/−3.2, lực cầu), cổng cứng, phân phối không bao giờ thành MUA, tái hiện TOP 0 với bộ cũ, mã MUA xếp trước watchlist, watchlist không ghi sổ cái, cờ watchlist trong ranking_history, tiêu đề 2 tầng, mô phỏng thoát lệnh T+2.5 (đóng băng T+1, T+2 theo giá đóng, gap mở cửa, TP2 chờ hàng về, nhãn TP1, cùng ngày thủng SL & chạm TP1 tính thua), `evaluate_policy` và render dashboard (tiêu đề "TOP n + m WATCHLIST", badge lý do watchlist).
- Cập nhật `tests/test_formula_fixes_batch2.py::test_scan_reports_reject_reasons_when_top_0` sang mã lý do `thanh_khoan_duoi_10ty`.
- Toàn bộ suite: `python -m pytest` 227/227 pass.
