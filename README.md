# Neiro-Stock-VN: Quantitative & Fundamental Trading System (Quantamental)
> Hệ thống định lượng dòng tiền kết hợp phân tích cơ bản chuyên sâu (Quantamental Architecture) dành riêng cho **Thị trường Chứng khoán Việt Nam (HOSE, HNX, UPCoM & Phái sinh VN30F1M)**.

---

## 1. Giới Thiệu & Triết Lý Cốt Lõi

**Neiro-Stock-VN** được kế thừa các nguyên lý định lượng tinh hoa từ hệ thống giao dịch vi cấu trúc vàng **Neiro-Quant**, nhưng được thiết kế lại toàn diện để thích ứng hoàn hảo với các đặc thù vi mô của thị trường chứng khoán Việt Nam:

| Trục So Sánh | Thị Trường Vàng Quốc Tế (Neiro-Quant) | TTCK Việt Nam (Neiro-Stock-VN) |
|---|---|---|
| **Sản phẩm trọng tâm** | Gold Futures (`GCZ26`), CME Options (`OGX26`), XAUUSD Spot | Cổ phiếu cơ sở (HOSE, HNX, UPCoM), HĐTL Chỉ số (`VN30F1M`) |
| **Công cụ phái sinh** | Chuỗi quyền chọn CME cực sâu (Greeks, Net GEX, DEX, VEX) | HĐTL VN30F1M, Chứng quyền có bảo đảm (Covered Warrants) |
| **Chu kỳ thanh toán** | T+0 tức thì (mua bán khớp và tất toán ngay) | **T+2.5 / T+1.5** (rủi ro kẹt hàng qua đêm, không thể cắt lỗ ngay) |
| **Biên độ giá** | Không biên độ trần/sàn (biến động liên tục 24/5) | **HOSE $\pm 7\%$, HNX $\pm 10\%$, UPCoM $\pm 15\%$, VN30F1M $\pm 7\%$** |
| **Cấu trúc phiên** | Giao dịch điện tử liên tục 23h/ngày | ATO (09:00-09:15), Khớp lệnh liên tục, **ATC (14:30-14:45)** |
| **Lực lượng dẫn dắt** | Dealer / Market Makers toàn cầu, Quỹ CTA, Ngân hàng TW | Cá nhân nhỏ lẻ ($80-85\%$), **Khối ngoại, Tự doanh CTCK** |
| **Động lực giá** | Lãi suất thực TIPS, DXY, Địa chính trị, Gold Flow ETF | **Tăng trưởng EPS/Doanh thu, Chu kỳ ngành, Lãi suất NHNN, Margin** |

### Triết Lý Quantamental (Quant + Fundamental)
- **Không đoán mò đỉnh đáy, loại bỏ chỉ báo kỹ thuật trễ:** Tuyệt đối không dùng các chỉ báo kỹ thuật đơn lẻ (RSI, MACD, Bollinger Bands) để dự báo.
- **Hợp lưu 2 trụ cột:**
  1. **Chất lượng cơ bản định lượng (Fundamental Quant):** Lọc doanh nghiệp bằng thang điểm **Piotroski F-Score (0-9)**, tốc độ tăng trưởng doanh thu/lợi nhuận cốt lõi (Core EBIT, EPS), kiểm tra chất lượng dòng tiền kinh doanh ($CFO / Net Income > 1.0$), và định giá phân vị lịch sử 3-5 năm (P/E, P/B Historical Bands).
  2. **Cấu trúc vi mô sổ lệnh & dòng tiền (Microstructure & Order Flow):** Phân tích bản đồ thanh khoản **Volume Profile (POC, HVN, LVN / Air Pockets)**, áp lực mua/bán chủ động ($OFI$), quét lệnh lô lớn của Cá mập ($\ge 100k$), theo dõi dòng tiền mua bán ròng của Khối ngoại & Tự doanh, và đo độ lệch Basis HĐTL VN30F1M.
- **Quản trị rủi ro chu kỳ T+2.5:** Áp dụng chiến lược **Rolling Inventory (Đệm hàng sẵn có T+0)** và công cụ phòng hộ danh mục bằng Short VN30F1M khi thị trường gãy hỗ trợ quan trọng.

---

## 2. Kiến Trúc Định Lượng Toàn Diện (System Engines & Tiers)

> ⚠️ **Trạng thái thực tế (ADR-039, 07/12/2026):** không phải mọi Tier dưới đây đều tham gia chọn mã live, và chiến lược **chưa chứng minh kỳ vọng dương** trên dữ liệu thật — xem mục 4.29.

1. **Tier 1 - Quantitative Fundamental Screening:** Bộ lọc tự động CANSLIM, Piotroski F-Score $\ge 7$, CFO/NI $> 1.0$, và P/E Percentile Banding.
2. **Tier 2 - Market Microstructure & Order Flow:** Volume Profile tại từng mức giá (Point of Control POC, Value Area VAH/VAL 70%, High Volume Nodes HVN, Low Volume Nodes / Air Pockets LVN) và Order Flow Imbalance (OFI).
3. **Tier 3 - Institutional Smart Money Tracking:** Giám sát dòng tiền Khối ngoại ($\Delta Foreign$), Tự doanh CTCK ($\Delta Prop$), Lệnh thỏa thuận và Chỉ số phân kỳ dòng tiền Cá mập (SMDI).
4. **Tier 4 - Derivatives VN30F1M Basis & Hedging:** Đo lường chênh lệch Basis ($VN30F1M - VN30$), phát hiện bẫy đáo hạn phái sinh và tính toán tỷ lệ Short phòng hộ cho danh mục cơ sở.
5. **Tier 5 - Macro & Sector Rotation (RRG):** Mô hình Relative Rotation Graph định lượng sức mạnh giá ($RS\text{-Ratio}$) và gia tốc ($RS\text{-Momentum}$) của 12 nhóm ngành trên sàn.
6. **Tier 6 - T+2.5 Risk & Position Sizing:** Định lượng quy mô giải ngân an toàn theo $ATR(14)$, kiểm soát tỷ lệ Margin và cảnh báo sớm nguy cơ Force Sell chéo.
7. **Tier 7 - Dynamic Trailing Stop & Ranking History (ADR-006):** Initial SL, Break-Even Ratchet tại $1.5R$, Chandelier Exit đỉnh $2.0 \times \text{ATR}$, và theo vết $\Delta Rank$ chuỗi thời gian.
8. **Tier 8 - Resilient Fallback & Credential Sanitization (ADR-007):** Khử nhiễu khoảng trắng/ký tự ẩn secrets, đèn báo dữ liệu, và fallback bảng giá công khai Entrade/DNSE.
9. **Tier 9 - Client-Side Auto-Reload & Live Countdown Timer (ADR-008):** Đếm ngược thời gian thực, nút nạp lại tức thì `⚡ Tải lại ngay`, và đóng dấu múi giờ VN (UTC+7).
10. **Tier 10 - Background Anti-FOMO Signal Ledger & Chasing Prevention (ADR-009):** Sổ cái tín hiệu ngầm 100% trên GitHub Actions, đo trượt giá sau 4-5 ngày, cấm mua đuổi $> +5.0\%$ (`EXTENDED_NO_CHASING`), xuất bản `advisory_scorecard.md`.
11. **Tier 11 - 5-Minute Live Dynamic Price Polling & Local Watcher (ADR-010):** Kéo trực tiếp giá khớp lệnh thời gian thực 5 phút/lần từ Public Datafeed VPS (CORS `*`), tự động đổi màu chuẩn sàn (Tím/Xanh/Đỏ/Vàng), đếm lùi 300s và hỗ trợ cờ `--watch` chạy ngầm cục bộ.

---

## 3. Cấu Trúc Dự Án

```
Neiro-Stock-VN/
├── .agents/skills/               # 25 bộ kỹ năng chuẩn cho AI Coding Agents
├── docs/
│   ├── spec.md                   # Bản đặc tả kỹ thuật chi tiết hệ thống
│   ├── architecture.md           # Kiến trúc hệ thống và luồng dữ liệu toàn cảnh
│   ├── thuat_ngu_quant_vn.md     # Từ điển thuật ngữ Quantamental & Vi cấu trúc TTCK VN
│   ├── TRADER_PLAYBOOK_VN.md     # Cẩm nang tác chiến thực chiến cho Trader / Quỹ
│   ├── google_sheets_setup.md    # Hướng dẫn thiết lập Google Sheets, Looker Studio & ML
│   ├── plans/                    # Kế hoạch triển khai & Ma trận đối chiếu Trước/Sau (PLAN-2026-T25-RETAIL)
│   └── decisions/                # Architecture Decision Records (ADRs: ADR-001 -> ADR-040)
├── src/
│   ├── collector/                # Thu thập & chuẩn hóa dữ liệu TTCK VN, Google Sheets Client (ADR-011/018), cổng lọc 2 tầng MUA/WATCHLIST `entry_gates.py` (ADR-035), cổng giờ/chống quét trùng `scan_guard.py`, định dạng báo cáo `scan_report.py` (ADR-040)
│   ├── fundamental_engine/       # Bộ lọc Piotroski F-score, EPS, PE/PB Banding
│   ├── microstructure_engine/    # Volume Profile (POC/HVN/LVN), OFI, Basis VN30F1M
│   ├── sector_engine/            # Mô hình luân chuyển ngành RRG & Độ rộng thị trường
│   ├── risk_engine/              # Quản trị T+2.5, Rolling Position, ATR Sizing, Signal Tracker & ML (ADR-009/011), time-stop theo xu hướng VN-Index `time_stop.py` (ADR-036)
│   ├── backtesting/              # Walk-Forward Backtesting T+2.5 (Look-ahead & PIT Defense), replay cổng lọc `gate_replay.py` (ADR-035)
│   ├── ml/                       # Tiền xử lý ML (Winsorization, Robust Scaling, Purged CV) & Kiểm toán (ADR-022)
│   └── hud/                      # Giao diện Tactical Terminal Web Đa Tab (Auto-Reload, Dark Mode)
├── data/                         # Dữ liệu mẫu benchmark, ranking_history.jsonl, active_signals.jsonl, ml_signals_dataset.csv
├── exports/                      # Tệp HTML Terminal xuất bản (GitHub Pages)
├── reports/                      # Báo cáo đánh giá hệ thống & ML (system_and_ml_evaluation.md)
├── tests/                        # Kiểm thử tự động Unit & Math verification (293 test; xem kết quả CI mới nhất)
├── AGENTS.md / GEMINI.md         # Quy tắc bắt buộc gọi Skill & Zero-Waste Mandate
├── requirements.txt              # Thư viện Python phụ thuộc
├── pyproject.toml                # Cấu hình ruff & pytest
└── README.md                     # Hướng dẫn tổng quan & Bắt đầu nhanh
```

---

## 4. Hướng Dẫn Bắt Đầu Nhanh (Quick Start)

### 4.1. Cài đặt môi trường
```bash
# Clone repository từ GitHub
git clone https://github.com/DaniNguyen2509/Neiro-Stock-VN.git
cd Neiro-Stock-VN

# Khởi tạo môi trường ảo Python
python -m venv .venv
.venv\Scripts\activate

# Cài đặt thư viện phụ thuộc
pip install -r requirements.txt
```

### 4.2. Chạy kiểm thử tự động
```bash
# Chạy 100% Unit Tests xác minh tính toán toán học, API Resilience, T+2.5 Backtest & ML Preprocessor (293 test; xem kết quả CI mới nhất)
python -m pytest tests/ -v --tb=short
# Kiểm tra quy chuẩn mã nguồn (Ruff — CI chạy cùng lệnh, bộ luật cố định E4/E7/E9/F/B023 trong pyproject.toml)
python -m ruff check src scripts tests
python -m ruff check src/ tests/
```

### 4.3. Chạy các module định lượng & Đánh giá hệ thống
```bash
# 1. Chạy Đánh Giá Toàn Diện Hệ Thống & Machine Learning (ADR-022)
python scripts/evaluate_system_and_ml.py

# 2. Chạy bộ lọc Quantamental Cổ phiếu (F-score, P/E Banding)
python -m src.fundamental_engine.screener --top 20

# 3. Phân tích Volume Profile và vùng thanh khoản cho cổ phiếu (ví dụ HPG)
python -m src.microstructure_engine.volume_profile --symbol HPG

# 4. Phân tích luân chuyển dòng tiền ngành (RRG Rotation)
python -m src.sector_engine.rrg_rotation

# 5. Quét tự động Top 20 Siêu cổ phiếu chân sóng, BCTC 4 quý & Tin tức (Fialda VIP Expert Scanner)
python -m src.collector.fialda_scanner --top 20 --save-report reports/latest_scan.md --generate-terminal

# 6. Chạy Kiểm Định Lịch Sử Thực Chiến 3 Năm (2024 - 2026) Chống Look-Ahead (ADR-026)
python -m src.backtesting.walk_forward --real-data

# 7. Xuất Bản Dashboard Web Đa Tab
python -m src.hud.terminal --output exports/index.html

# 8. So sánh bộ ngưỡng cổng lọc ADR-033 vs ADR-035 trên OHLCV thật 2024-2026 (ADR-035)
python -m src.backtesting.gate_replay --real-data

# 8b. So sánh time-stop ADR-024 vs ADR-036 (theo xu hướng VN-Index) trên OHLCV thật (ADR-036)
python -m src.backtesting.gate_replay --real-data --compare-time-stop

# 8. Chạy chế độ Watcher ngầm trên máy cá nhân (Tự động cập nhật 5 phút/lần)
python -m src.hud.terminal --watch --interval 300
```

### 4.4. Cấu hình Tài khoản VIP Fialda (Tùy chọn cục bộ)
Tạo file `.env` từ file mẫu `.env.example`:
```bash
cp .env.example .env
```
Điền thông tin tài khoản VIP:
```env
FIALDA_USERNAME=your_vip_email@example.com
FIALDA_PASSWORD=your_password
```
*Lưu ý:* File `.env` được bảo vệ nghiêm ngặt trong `.gitignore` và không bao giờ được commit lên Git. Hệ thống tự động fallback sang bộ dữ liệu mẫu benchmark nếu không có tài khoản.

### 4.5. Tự Động 100% Trên GitHub (Xem Mọi Lúc Mọi Nơi 24/7)
Hệ thống được trang bị workflow **GitHub Actions CI/CD** tự động hoàn toàn:
- **Lịch trình quét tự động 30 phút/lần chuẩn POSIX (Giờ Việt Nam - Thứ 2 đến Thứ 6):**
  - **Phiên sáng:** `09:15`, `09:45`, `10:15`, `10:45`, `11:15`, `11:45` (Quét từ mở cửa ATO đến hết phiên sáng).
  - **Phiên chiều:** `13:15`, `13:45`, `14:15`, `14:45` (Quét hấp thụ tin tức trưa, hàng T+2.5 về tài khoản và đón sóng ATC).
  - **Chốt phiên:** `15:05` (Chốt dữ liệu đóng cửa phiên chính thức toàn thị trường).
  - **Chốt Tự doanh & Khối ngoại chiều:** `17:30` (Cập nhật sớm dòng tiền Tự doanh CTCK & Thỏa thuận cá mập).
  - **Chốt sổ toàn diện buổi tối (EOD Final Smart Money):** `19:00` (Khóa băng toàn diện 100% dòng tiền Tự doanh, Khối ngoại, Phái sinh VSDC để review chiến lược tối).
- **Kích hoạt thủ công bất kỳ lúc nào:** Vào tab **Actions** trên GitHub (trên máy tính hoặc ứng dụng di động GitHub Mobile) -> Chọn workflow **Fialda VIP Expert Scanner & GitHub Pages Deploy** -> Bấm **Run workflow**.
- **Địa chỉ truy cập Dashboard trực tiếp trên Mobile/Web:**
  - **GitHub Pages:** `https://daninguyen2509.github.io/Neiro-Stock-VN/` (Giao diện Dark Mode tương tác mượt mà trên iPhone/Android với Top 20 cổ phiếu, BCTC 4 quý, Tin tức & Sự kiện; tích hợp **Bộ đếm ngược Live Countdown 300s, Tự động kéo giá Live 5 phút/lần từ VPS Datafeed & Auto-Reload** không cần bấm F5).
  - **GitHub Mobile App:** Mở lượt chạy Action bất kỳ, bảng xếp hạng Top 20 và **Báo Cáo Đối Chiếu Sổ Cái Tín Hiệu & Radar Chống Mua Đuổi (Advisory Scorecard)** hiển thị tức thì ngay trong tab **Summary**.
- **Cấu hình GitHub Secrets:**
  Vào repository: **Settings** -> **Secrets and variables** -> **Actions** -> Thêm 2 Secrets:
  - `FIALDA_USERNAME`: Email tài khoản Fialda VIP.
  - `FIALDA_PASSWORD`: Mật khẩu tài khoản Fialda VIP.
- **Kích hoạt GitHub Pages:**
  Vào **Settings** -> **Pages** -> Tại mục **Build and deployment**, chọn **Source: Deploy from a branch** với Branch là **gh-pages / (root)** để xem trực tiếp ngay lập tức tại:
  `https://daninguyen2509.github.io/Neiro-Stock-VN/`

### 4.6. Sổ Nhật Ký Tín Hiệu Online, Ma Trận Dòng Tiền Kép & Machine Learning Dataset (ADR-011)
- **Ma Trận Dòng Tiền Kép (Dual Flow Matrix):** Phân định 4 trạng thái dòng tiền định chế (`🟢🟢 SIEU_SONG` Đồng thuận Ngoại + Nội gom, `🟢 NOI_CAN_HANG` Sóng Quỹ nội gom cân sạch cung xả giá thấp, `🔵 NGOAI_DO_GIA`, `🔴 RUI_RO_XA`). Giúp phân biệt rõ bản chất "Ngoại bán nhưng Quỹ nội gom thì cổ phiếu vẫn vào siêu sóng".
- **Sổ Nhật Ký Tự Động & Google Sheets Webhook:** Tự động đồng bộ các khuyến nghị lên Google Sheets qua Apps Script Webhook siêu nhẹ, kết nối trực tiếp với **Google Looker Studio** hiển thị Dashboard phân tích trực quan 100% miễn phí.
- **Tập Dữ Liệu Huấn Luyện AI/ML (`data/ml_signals_dataset.csv`):** Tự động xuất bản và duy trì cấu trúc dữ liệu phẳng không rò rỉ tương lai ($T_0$ features vs $T+2.5/T+5$ outcomes) cho phép tải trực tiếp vào Google Colab (`pd.read_csv(...)`) để train mô hình Machine Learning.

### 4.7. Đồng Bộ Hóa Toàn Diện Dashboard, Live Ticker 30 Giây & Fallback Biến Động Thứ Hạng (ADR-012)
- **Xóa Bỏ Hoàn Toàn Hardcode:** 4 Thẻ chỉ số Header (Chênh lệch Basis, Dòng tiền Cá mập Ngoại/Nội, Độ rộng danh mục, Ngành dẫn dắt RRG) được tính toán động 100% từ dữ liệu thực tế, giải quyết triệt để tình trạng số liệu thẻ mâu thuẫn với bảng Top 20 bên dưới.
- **Vòng Lặp Kéo Giá Live 30 Giây (Live Ticker Stream):** JavaScript trình duyệt tự động cập nhật giá khớp lệnh và `% Biến động` mỗi 30 giây trực tiếp từ VPS Datafeed, đồng thời đánh giá lại Vùng Mua (`MUA ĐUỔI ⚠️`), Cắt Lỗ (`CHẠM SL 🔴`) và Chốt Lời (`ĐẠT TP1 🎯`) theo thời gian thực.
- **Cơ Chế Fallback Lịch Sử Cột Kỳ Trước:** Tự động tra cứu toàn bộ lịch sử quét để so sánh rank với lần xuất hiện gần nhất của cổ phiếu. Nếu mã chỉ tạm rớt khỏi Top 20 một phiên quét rồi quay lại, hệ thống sẽ tính toán $\Delta Rank$ chính xác dựa trên rank cũ thay vì gán nhãn `🆕 MỚI` gây nhiễu.

### 4.8. Quy Chuẩn Audit Dashboard Đa Tầng & Audit Từng Cột Dữ Liệu Thực Chiến (ADR-013)
- **Bộ Kỹ Năng Độc Quyền `multi-layer-dashboard-audit`:** Định hình quy trình kiểm định 3 tầng độc lập (Tầng 1: Presentation & Stream, Tầng 2: Data Pipeline & Continuity, Tầng 3: Column-by-Column Domain Logic) chống lại hội chứng "Hút tầm nhìn" (Tunnel Vision).
- **Điều Luật Bắt Buộc Tối Cao (AGENTS.md & GEMINI.md):** Bắt buộc mọi AI model khi review giao diện phải audit chi tiết từng cột số liệu, đặt mình vào vị thế nhà đầu tư thực tế (Investor Persona Test), tuyệt đối không dừng lại ở việc sửa lỗi hiển thị bề nổi.

### 4.9. Chẩn Đoán Bảng Dashboard Bị Đứng, Khử Nghẽn Scheduler và Phòng Vệ Client Live Stream (ADR-015)
- **Khử Nghẽn Hàng Đợi GitHub Actions (Scheduler Decollision):** Chuyển dịch toàn bộ các mốc cron sang phút lệch (`:18`, `:48`, `:08`, `:35`) thay vì các mốc tròn phổ biến (`:00`, `:15`, `:30`, `:45`) nhằm tránh tình trạng bị GitHub Scheduler drop hoặc delay hàng tiếng đồng hồ do quá tải bot toàn cầu.
- **Phòng Vệ Client Live Stream (WAF HTML Guard):** Tăng cường hàm JavaScript `fetchLivePrices()` tại Dashboard để kiểm tra dữ liệu trước khi parse JSON, ngăn chặn triệt để tình trạng máy chủ ngoài trả về mã HTML lỗi (WAF / Rate limit) khiến client bị rơi vào trạng thái `Offline` đóng băng.
- **Đồng Bộ Hoàn Toàn Nhánh Main:** Bổ sung `exports/index.html` và `exports/404.html` vào quy trình commit tự động của GitHub Actions, đảm bảo nhánh `main` và nhánh `gh-pages` luôn luôn đồng nhất số liệu quét mới nhất.

### 4.10. Tích Hợp External Cron Webhook Dispatch & Cloudflare Worker (ADR-016)
- **Khắc Phục Triệt Để Drop/Delay Queue:** Mở rộng workflow `.github/workflows/scanner_and_pages.yml` hỗ trợ sự kiện `repository_dispatch` (types: `[external_scan, fialda_scan]`).
- **Cloudflare Worker Serverless Cron (`scripts/cloudflare_worker_cron.js`):** Script serverless miễn phí 100% (100.000 req/ngày), kích hoạt đúng từng giây với độ trễ 0s và không phụ thuộc vào hạ tầng native scheduler của GitHub.
- **CLI Dispatch Độc Lập (`scripts/trigger_scan.py`):** Cung cấp công cụ dòng lệnh tiêu chuẩn (zero dependencies) hỗ trợ gửi yêu cầu dispatch qua cả 2 giao thức `repository_dispatch` và `workflow_dispatch`.
- **Hướng Dẫn Cấu Hình Webhook 0-Code (`docs/guides/EXTERNAL_CRON_SETUP.md`):** Tài liệu hóa chi tiết cách kết nối dịch vụ `cron-job.org` với GitHub Fine-Grained Personal Access Token (PAT).

### 4.11. Hệ Thống Bảo Vệ Nhà Đầu Tư Nhỏ Lẻ T+2.5, Hợp Nhất Neo T0 Anti-FOMO & Khóa Sàn Trung Thực (ADR-017 — Accepted)
- **Thanh lọc Dữ liệu & Cổng chặn Đu đỉnh Pre-T0:** Loại bỏ hoàn toàn ước lượng dòng tiền nội giả định (`1.5x`), khôi phục cảnh báo `🔴 NGUY HIỂM XẢ`, tính `ADTV20` trung bình 20 phiên thực chất (`>= 15 tỷ`, từ ADR-035: `>= 10 tỷ`) và chặn mua đỉnh phân phối (`Acc/Diss = E`, khoảng cách tới `Volume Profile POC > 2.5 * ATR(14)`, từ ADR-035: `> 3.0 ATR`).
- **Cắt lỗ Cấu trúc Chịu nhiệt T+2.5 & Cầu chì Độ rộng Thị trường (`market_breadth.py`):** Mở biên SL cá thể hóa `[-4.5%, -7.5%]` theo $\sqrt{2.5} \times \text{ATR}_{14}$ và nền `VAL`, cộng bù `0.40%` phí/thuế hai chiều vào `TP1/TP2`; tự động bật banner đỏ `⛔ CẦU CHÌ T+2.5 KÍCH HOẠT: TẠM NGỪNG MUA MỚI` khi độ rộng VN-Index `< 35%` hoặc `Basis VN30F1M <= -8.0`.
- **Hợp nhất Sổ cái Anti-FOMO lên Dashboard & Định cỡ Nhỏ lẻ Cold-Start:** Neo cứng `Vùng Mua` vào `entry_original` ngày `T0`, chặn 100% mã vừa gãy `STOPPED_OUT` (cooldown 3 phiên), khóa `BULL_TRAP_REJECT` theo `MFE`, áp trần `<= 20% NAV`/mã (`0% Margin`) cho tài khoản `0%` đệm `T+0` kèm cảnh báo lô chẵn `100 cp` HOSE; xuất bản trực tiếp **Tab 2: Sổ Cái Vị Thế Khuyến Nghị & Theo Dõi Lãi/Lỗ PnL (T+ Tracker)** với cơ chế tự động rời bảng khi đạt mục tiêu toàn vòng TP2 và cập nhật live PnL thời gian thực từ VPS (Xem chi tiết tại [`ADR-020`](docs/decisions/ADR-020-tab2-active-positions-tracker-and-tp-lifecycle.md) và [`docs/plans/RETAIL_T25_BLINDSPOT_REMEDIATION_PLAN.md`](docs/plans/RETAIL_T25_BLINDSPOT_REMEDIATION_PLAN.md)).

### 4.12. Đại Tu Tầng API & Data Crawling — Connection Pooling, Tự Doanh Thực Chứng & BCTC Đa Ngành (ADR-018 — Accepted)
- **Triệt Tiêu Nghẽn SSL/TLS Handshake:** Toàn bộ HTTP Client (`FialdaScanner`, `VNMarketClient`) sử dụng `requests.Session` Keep-Alive kèm `HTTPAdapter` & `Retry`, kết hợp nạp hàng loạt `Expert/GetExpertAZ` (>310 mã trong 1 request `~0.1s`), kéo tổng thời gian quét toàn thị trường xuống `~3.6s` với `0%` timeout.
- **Mở Khóa Dòng Tiền Tự Doanh Thực Tế & BCTC Đa Ngành:** Khai thác trực tiếp `Market/GetTuDoanhV2` cho Ma trận Dòng tiền Kép (`TD: +X.Xt`); tự động phân luồng BCTC chuẩn kế toán Ngân hàng (`TOI`/`PPOP` qua `GetFS_IncomeStatement_Bank`), Chứng khoán (`_Security`), Bảo hiểm (`_Insurance`) và Sản xuất (`_General`), chấm dứt triệt để lỗi `0.0 tỷ` doanh thu ngân hàng và loại bỏ hoàn toàn lịch cổ tức giả khi online (`Event/GetRecentEvents` fallback).
- **Chuẩn Hóa Đơn Vị Live VPS (`1e6`) & Hiển Thị Song Hành Khối Ngoại Rổ Top vs. Toàn Sàn:** Sửa lỗi chia sai `1,000` lần cho `fBValue/fSValue` (đơn vị `1,000 VND`) trên Client JS; định danh rõ thẻ `Khối Ngoại Ròng: Rổ Top vs. Toàn Sàn` trên Dashboard so sánh trực tiếp số liệu Rổ Top với toàn sàn HOSE/VN-Index theo chỉ số độ lệch $\Delta \text{Flow}$; đồng bộ trực tiếp từng dòng cột `Khối Ngoại` khớp với Thẻ Header Smart Money; bổ sung failover hai chiều `Entrade <-> Fialda TradingView/GetOHLC <-> VPS Datafeed` và chặn false-positive trang đăng nhập HTML trên `GoogleSheetsLedgerClient`.

---

## 5. Quy Chuẩn Vận Hành AI Agent (Zero-Waste & Skill Protocol)

- **Bắt buộc gọi Skill trước mọi hành động:** Mỗi lượt phản hồi của AI model đều phải kiểm tra và áp dụng skill từ `.agents/skills/` tương ứng với công việc (xem chi tiết tại `AGENTS.md` và `GEMINI.md`).
- **Tiêu chuẩn Zero-Waste:** Toàn bộ dự án luôn được giữ siêu nhẹ (< 15MB), tự động thu hồi RAM, xóa cache tạm thời sau khi xử lý dữ liệu.
- **Đồng bộ tài liệu (Documentation-First):** Bất kỳ nâng cấp tính năng hoặc thay đổi logic nào đều phải được cập nhật ngay vào `docs/spec.md` và `docs/architecture.md`.



### 4.13. Cổng Mua Mới Chặt Chẽ & Sổ Cái ML v2 (ADR-019 - Accepted)

- **6 cổng Mua Mới:** chặn gãy nền dưới POC/VAL, bất biến vùng giá `SL < Entry <= TP1 < TP2`, cấm bắt dao rơi sau T0 (`< -2.5%`), đồng bộ Cầu chì vĩ mô xuống Sổ cái/Scorecard, `HIGH` hạ xuống thăm dò, đếm phiên giao dịch thực (loại T7/CN/lễ), Fail-Caution khi mất dữ liệu độ rộng, chặn doanh nghiệp lỗ (EPS TTM < 0) và Ngân hàng CAMEL yếu.
- **Dữ liệu ML:** `data/ml_signals_dataset.csv` hợp nhất `active_signals.jsonl` và `data/signal_history_ml.jsonl` theo `signal_id`. Khi huấn luyện, lọc `is_ml_ready == True`. Chi tiết: [`docs/google_sheets_setup.md`](docs/google_sheets_setup.md).

### 4.14. Tìm Kiếm Định Lượng & Đánh Giá Cổ Phiếu Tức Thì (Quant Quick-Check Search) (ADR-021 — Accepted)
- **Kiến Trúc Pre-Computed Snapshot Search (Client-Side JS):** Khi sinh Terminal Dashboard, nhúng sẵn snapshot `QUANT_SEARCH_SNAPSHOT` gọn nhẹ chứa thông tin toàn bộ cổ phiếu theo dõi và track record quá khứ.
- **Tìm Kiếm Tức Thì Trên RAM Trình Duyệt (< 1ms, 0% Tải Server):** Người dùng nhập bất kỳ mã cổ phiếu nào (hoặc bấm các pill gợi ý TCH, SSI, HPG, FPT...) để xem ngay chẩn đoán Cổng mua Tier 21 (`VÙNG MUA CHUẨN 🟢`, `THĂM DÒ <=30% 🟡`, `CẤM MUA ĐUỔI ⛔`, `SUY YẾU/CHỜ TẠO ĐÁY 🛑`, hoặc `CẦU CHÌ VĨ MÔ 🛑`).
- **Bộ Chỉ Số Quantamental & Thống Kê Quá Khứ (Track Record):** Đánh giá RS 1M, Piotroski F-Score, IBD Composite, Tích lũy Order Flow A-E, Động lượng RRG, Dòng tiền Cá mập Dual Flow; trích xuất trực tiếp số lần khuyến nghị, tỷ lệ Thắng/Thua, Win Rate % và Lợi nhuận trung bình % từ `data/active_signals.jsonl` và `data/ml_signals_dataset.csv`.
- **Anti-Junk Guard:** Cảnh báo đỏ bảo vệ vốn trước các mã thanh khoản yếu (< 15 tỷ; từ ADR-035 dùng chung ngưỡng MUA 10 tỷ) hoặc ngoài danh mục định lượng. Chi tiết tại [`docs/decisions/ADR-021-quant-quick-check-search-instant-evaluation.md`](docs/decisions/ADR-021-quant-quick-check-search-instant-evaluation.md).

### 4.15. Cơ Chế Duy Trì Vị Thế Trong Ngày & Chuyển Giao Tab 2 (ADR-023 — Accepted)
- **Duy trì trong ngày trên Tab 1 (Same-Day Retention):** Giữ chân các mã khuyến nghị trong ngày $T_0$ và còn hiệu lực trên Bảng Khuyến Nghị Tab 1 trong suốt phiên, bất kể biến động ranking buổi chiều; tự động cập nhật cấm mua đuổi nếu giá bứt phá $> +1.5\%$.
- **Chuyển giao $T+1$ sang Tab 2:** Khi bước sang ngày tiếp theo ($T \ge 1$), nhường chỗ cho cơ hội mới trên Tab 1 và chuyển toàn bộ theo dõi sang Tab 2 (T+ Tracker). Chi tiết tại [`docs/decisions/ADR-023-intraday-signal-retention-policy.md`](docs/decisions/ADR-023-intraday-signal-retention-policy.md).

### 4.16. Kiểm Soát Cắt Lỗ Đáy Chu Kỳ & Tất Toán Hết Sóng (ADR-024 — Accepted)
- **True Low Stop Loss:** So sánh ngưỡng cắt lỗ với đáy thực tế chu kỳ nắm giữ `min(cur_price, low_price, min_price_reached)` thay vì chỉ snapshot giá 30 phút, triệt tiêu 100% thiên kiến sống sót và lãi ảo (như ca VCI thủng đáy 18.05 vi phạm stop 18.58).
- **Time-Stop T+7 Capital Rotation:** Tự động tất toán sau 7 phiên giao dịch thực tế nếu $PnL < +3.0\%$ để thu hồi sức mua luân chuyển dòng vốn (từ ADR-036: luật này chỉ áp dụng khi VN-Index ≤ MA50; khi VN-Index > MA50 chỉ tất toán lệnh đang lỗ — xem mục 4.26).
- **Sổ Cái Tab 2 Tinh Gọn (Anti-Clutter UI):** Bảng chính chỉ giữ các vị thế đang chạy thực chiến (~12 mã); toàn bộ mã đã đóng (TP2, Cắt lỗ, Hết sóng T+7) được chuyển vào ngăn collapsible lưu trữ lịch sử minh bạch. Chi tiết tại [`docs/decisions/ADR-024-true-low-stop-loss-and-time-stop-rotation.md`](docs/decisions/ADR-024-true-low-stop-loss-and-time-stop-rotation.md).

### 4.17. Tự Động Lưu Trữ Vòng Đời Tín Hiệu Đã Đóng & Chuẩn Hóa Logic Hiển Thị Bảng Lịch Sử Vị Thế (ADR-027 — Accepted)
- **Tự động lưu trữ vòng đời (Automatic Lifecycle Archival):** Tự động chuyển các vị thế đã đóng sau 3 phiên giao dịch sang `data/signal_history_ml.jsonl`, giải phóng `data/active_signals.jsonl` luôn ở trạng thái tinh gọn (<15KB) và bảo toàn tiêu chuẩn Zero-Waste.
- **Minh bạch dòng thời gian:** Bổ sung cột `Ngày Vào T0` và `Ngày Đóng` vào bảng lịch sử vị thế.
- **Bất biến miền Cắt Lỗ (Stopped-Out Domain Invariant):** Chuẩn hóa Giá đóng của vị thế cắt lỗ thành `min(current_price, stop_loss)`, đảm bảo PnL luôn mang dấu âm/hòa vốn, triệt tiêu hoàn toàn lỗi hiển thị PnL dương cạnh nhãn Cắt Lỗ. Chi tiết tại [`docs/decisions/ADR-027-signal-lifecycle-auto-archive-and-closed-positions-domain-audit.md`](docs/decisions/ADR-027-signal-lifecycle-auto-archive-and-closed-positions-domain-audit.md).

### 4.18. Tab Vị Thế Đã Khuyến Nghị (TP/SL), Chỉ Số Đánh Giá Tại T0 & AI Tự Học Hậu Kiểm (ADR-028 — Accepted)
- **Hiển thị đầy đủ chỉ số đánh giá tại thời điểm khuyến nghị ($T_0$ Snapshot):** Bổ sung cột `Chỉ Số Đánh Giá Tại T0` trên Tab 2 hiển thị toàn bộ vị thế đã khuyến nghị (Đang giữ, Chốt lời TP1/TP2, Cắt lỗ SL, Tất toán T+7) cùng 14 cột chỉ số gốc tại $T_0$.
- **Bộ máy AI tự học & tái đánh giá trên lệnh SL (`analyze_t0_sl_vs_tp_attribution`):** Tự động đối chiếu chỉ số $T_0$ giữa nhóm lệnh thắng (`TP`) và nhóm lệnh thua (`SL`), xếp hạng độ quan trọng của từng chỉ số và đề xuất quy tắc siết bộ lọc cho các kèo tiếp theo. Chi tiết tại [`docs/decisions/ADR-028-t0-metrics-audit-tab-and-sl-post-mortem-attribution.md`](docs/decisions/ADR-028-t0-metrics-audit-tab-and-sl-post-mortem-attribution.md).

### 4.19. Hợp Nhất Sổ Cái Vị Thế & Đối Soát Chỉ Số T0 Thành Một Bảng Tổng Hợp Duy Nhất (ADR-029 — Accepted)
- **Hợp nhất Tab 2 & Tab 3 thành 1 bảng tổng hợp duy nhất (Hybrid Unified Cockpit):** Kết hợp toàn diện dữ liệu vị thế đang nắm giữ và lịch sử đã đóng (TP1, TP2, SL, Time-Out T+7) vào một bảng duy nhất `TAB 2: SỔ CÁI & ĐỐI SOÁT VỊ THẾ TOÀN VÒNG (T+ TRACKER • T0 → TP/SL)`. Bảng có 8 cột tinh gọn với các ô dữ liệu đa tầng (multi-tiered stacked cells), loại bỏ 100% tình trạng phân mảnh thông tin hoặc cuộn ngang màn hình.
- **Thanh 5 bộ lọc tức thì & Phân tích AI Hậu Kiểm tích hợp:** Cung cấp bộ lọc nhanh Client-Side JS (`Tất Cả`, `🟢 Đang Nắm Giữ`, `🎯 Đã Chốt Lời TP`, `🛑 Đã Cắt Lỗ SL`, `⏱️ Tất Toán T+7`) và tích hợp trực tiếp bảng Phân tích Tự học Hậu kiểm SL vs TP vào khung collapsible `<details id="hud-tab-t0-audit" open>`, bảo toàn đầy đủ khả năng cập nhật live stream giá VPS. Chi tiết tại [`docs/decisions/ADR-029-unified-positions-and-t0-audit-cockpit.md`](docs/decisions/ADR-029-unified-positions-and-t0-audit-cockpit.md).

### 4.20. Chuẩn Hóa Typography & Bảng Màu Dark Cockpit Chống Chói Mắt (ADR-030 — Accepted)
- **Tối ưu trải nghiệm thị giác theo chuẩn Terminal định chế (Anti-Glare Design):** Chuyển màu mã cổ phiếu từ vàng cam rực sang trắng sáng tinh tế `#f8fafc`; làm dịu toàn bộ nhãn viết tắt kỹ thuật về màu xám trung tính `#64748b` để triệt tiêu hiện tượng xung đột màu neon.
- **Bảng màu dịu mắt & Translucent Pills:** Thay thế xanh laser và đỏ chói bằng Mint Green `#34d399` và Coral Red `#f87171`; áp dụng hiệu ứng nền mờ bán trong suốt `rgba(R,G,B,0.12)` viền mỏng; nâng cấp các nút Tab và bộ lọc sang chuẩn Dark Pill Slate `#1e293b` viền cyan thanh lịch. Chi tiết tại [`docs/decisions/ADR-030-dark-cockpit-anti-glare-ui-refinement.md`](docs/decisions/ADR-030-dark-cockpit-anti-glare-ui-refinement.md).

### 4.21. Cố Định Khung Cột Freeze Panes, Bảng Đơn Sắc Monochromatic & Tách Bạch 19 Cột Chỉ Số (ADR-031 — Accepted)
- **Cố định khung cột 2 chiều từ STT đến Chốt Lời TP (Dual-Axis Freeze Panes Grid - 9 Cột Cố Định):** Cố định hàng tiêu đề `thead th` khi cuộn dọc (`position: sticky; top: 0`) và cố định toàn bộ 9 cột đầu tiên từ `STT` đến `Chốt Lời (TP)` khi cuộn ngang (`position: sticky; left: ...`), giúp nhà đầu tư thoải mái kéo ngang soi các chỉ số kỹ thuật/dòng tiền chuyên sâu mà không bao giờ bị che khuất thông tin vị thế cốt lõi.
- **Bảng 1 màu đơn sắc thống nhất (Monochromatic Theme):** Thống nhất một tông màu tối sâu `#0b111e` cho toàn bộ container, hàng và ô bảng vị thế, loại bỏ hoàn toàn các dải màu vằn vện zebra striping.
- **Tách riêng 19 cột chỉ số độc lập:** Bóc tách toàn bộ chỉ số định lượng thành các cột chuyên biệt (`STT`, `Mã CP`, `Trạng Thái`, `Chu Kỳ (Ngày Vào T0 • Ngày Đóng)`, `Giá Vốn`, `Giá Thoát/Live`, `Lãi/Lỗ %`, `Cắt Lỗ SL`, `Chốt Lời TP`, `Điểm AI`, `Điểm IBD`, `RS 1M`, `Tích Lũy`, `Chu Kỳ RRG`, `Khối Ngoại`, `Tự Doanh`, `Nền POC (ATR)`, `Thanh Khoản`, `AI Chẩn Đoán & Quyết Nghị`). Chi tiết tại [`docs/decisions/ADR-031-tab2-freeze-panes-and-monochromatic-indicator-decomposition.md`](docs/decisions/ADR-031-tab2-freeze-panes-and-monochromatic-indicator-decomposition.md).

### 4.22. Cổng Thanh Toán T+2.5 Cho Lệnh Thoát, Nhãn Thắng Theo TP1 & Cập Nhật Sổ Cái Khi Quét Ra TOP 0 (ADR-032 — Accepted)
- **Cổng T+2.5:** Sổ cái không còn đóng lệnh cắt lỗ/chốt TP2 khi hàng chưa về (T0, T+1, sáng T+2). Thủng SL trong vùng đóng băng chỉ cảnh báo `⏳`; từ 13:00 phiên T+2 mới xét đóng lệnh, dựa trên đáy hình thành **sau khi hàng về** (`min_price_since_settled`). Bỏ dùng đáy 5 phiên `adjLow5DCandle` (chứa cả đáy trước T0).
- **Nhãn thắng theo TP1:** `target_win_binary` và nhãn `WIN_TP1` khi hết hạn chỉ được gán khi giá đã thực sự chạm TP1 (trước đây dùng ngưỡng MFE +5.0%, thấp hơn TP1 thực tế ≥ +7.15%).
- **Quét ra TOP 0 vẫn cập nhật vị thế mở:** Giá, SL/TP của các vị thế đang mở được cập nhật ở mọi phiên quét. Dữ liệu lịch sử đã đóng giữ nguyên nhãn cũ. Chi tiết tại [`docs/decisions/ADR-032-t25-settlement-gate-tp1-win-label-and-top0-ledger-update.md`](docs/decisions/ADR-032-t25-settlement-gate-tp1-win-label-and-top0-ledger-update.md).

### 4.23. Dữ Liệu Trung Thực, Giá Thoát Lệnh Thật, Sửa Công Thức F-3..F-10 & Cổng Giờ Quét (ADR-033 — Accepted)
- **Không bịa dữ liệu:** Mất kết nối Fialda / API chỉ số lỗi → hiển thị trống hoặc N/A (không còn Top 20, tin tức, BCTC mẫu hay VN30 = 1850). Bảng CAMEL ghi rõ là dữ liệu tham chiếu tĩnh. Báo cáo backtest gắn nhãn **dữ liệu tổng hợp (synthetic)**.
- **Giá thoát lệnh:** Lệnh đóng ghi `exit_price` / `realized_pnl_pct` (cắt lỗ = min(Stop, thị giá); TP2 = giá TP2; hết hạn = thị giá). Scorecard tách bảng "Lệnh vừa đóng"; nhãn quá hạn đếm theo phiên giao dịch.
- **Công thức:** Net R:R tính phí cả hai phía; Volume Profile trải KL trên dải High–Low; loại nến hôm nay chưa đóng khỏi ATR/ADTV/VP; trạng thái dòng tiền `⚪ TRUNG TÍNH`; thiếu rating không được cộng điểm; P/E tự tính từ giá/EPS; bỏ ép mua tối thiểu 100 cp; thống nhất ngưỡng đơn vị giá.
- **Vận hành:** Chỉ quét ngày giao dịch 08:45–20:00 (cờ `--force` khi chạy tay); bỏ trigger `push`; commit sổ cái trước khi deploy; log lý do loại mã khi TOP 0. Chi tiết tại [`docs/decisions/ADR-033-honest-data-exit-prices-formula-fixes-and-scan-guard.md`](docs/decisions/ADR-033-honest-data-exit-prices-formula-fixes-and-scan-guard.md).

### 4.24. Gia Cố Bảo Mật & Lịch Nghỉ 2027 (ADR-034 — Accepted)
- Bỏ log ký tự tài khoản/mật khẩu Fialda; escape tin tức/sự kiện bên thứ ba trên trang công khai; Worker `/scan` bắt buộc `POST` + `SCAN_TRIGGER_TOKEN`; Actions lên Node 24.
- Lịch nghỉ Tết Đinh Mùi 04–10/02/2027 và 03/09/2027 được loại khỏi số phiên giao dịch.
- **Chủ dự án cần tự làm:** đổi mật khẩu Fialda + cập nhật Secret, xoá log Actions cũ, deploy lại Worker. Chi tiết tại [`docs/decisions/ADR-034-security-hardening-and-2027-holidays.md`](docs/decisions/ADR-034-security-hardening-and-2027-holidays.md).

### 4.25. Cổng Lọc Vào Lệnh 2 Tầng MUA / WATCHLIST (ADR-035 — Accepted)
- **Vấn đề:** 22% phiên quét trong giờ GD (20/11–07/12/2026) ra TOP 0, chỉ 31% phiên có mã mua được. Nút thắt chính là cổng phân phối (Acc/Dist E) và cầu chì vĩ mô; các cổng POC/ADTV chủ yếu loại mã rác thanh khoản.
- **Bằng chứng thật:** Replay point-in-time 726 phiên OHLCV Entrade (2024–2026): mã bị loại vì "kéo xa POC" có PnL ròng +0.55%/lệnh, cao hơn nhóm qua cổng (−0.52%); chỉ cổng penny loại đúng (−3.21%). Sổ cái: mã hạng E dù khối ngoại mua ròng → 9/9 lệnh cắt lỗ (−3.87%) → **không nới cổng phân phối cho MUA**.
- **Thay đổi:** ADTV20 tối thiểu 15 → **10 tỷ**; trần POC +2.5 → **+3.0 ATR**; vùng (3.0, 3.5] ATR, vùng [−3.0, −2.0) ATR có lực cầu (đóng cửa ≥ 50% biên độ) và mã phân phối đủ thanh khoản → **WATCHLIST** (hiển thị lý do, không có quyền mua, không ghi sổ cái), cả khi cầu chì tắt. Mã MUA luôn xếp trước watchlist.
- **Kết quả replay (OOS 2026):** MUA 34.1 → 37.0 mã/phiên; Win TP1 14.2% → 14.4%; PnL ròng −1.31% → −1.27%; SL 30.5% → 30.1%; MDD Monte Carlo −41.4% → −38.6%. Lưu ý: kỳ vọng nền của chiến lược vẫn âm — bộ lọc không sửa được điều này.
- **Vận hành:** Log `Cong loc ADR-035: Pool N ma -> a ma MUA, b ma WATCHLIST. Ly do loai: … | Ly do watchlist: …`. Quay lui bộ ngưỡng cũ: Repository variable `NEIRO_ENTRY_GATE_POLICY=legacy`. Tái lập số liệu: `python -m src.backtesting.gate_replay --real-data`. Chi tiết tại [`docs/decisions/ADR-035-two-tier-entry-gates-buy-watchlist.md`](docs/decisions/ADR-035-two-tier-entry-gates-buy-watchlist.md).

### 4.26. Time-Stop Theo Xu Hướng VN-Index (ADR-036 — Accepted)
- **Vấn đề (F-11):** Time-stop ADR-024 tất toán sau 7 phiên nếu lãi < 3% trong khi TP1 cần +4.5…+8.7%; 26/98 lệnh đã đóng của sổ cái là TIME_OUT.
- **Bằng chứng thật:** Replay 27.182 lệnh MUA ADR-035 trên OHLCV Entrade 2024–2026 (danh mục 5 vị thế × 20% NAV, Monte Carlo 30 hoán vị). Nới time-stop chỉ có lợi khi thị trường khỏe; năm 2026 (VN-Index trên MA50 46.7% số phiên) bỏ time-stop làm NAV −31.6% → −37.9% và tỷ lệ cắt lỗ 30.4% → 58.4%. Luật cũ **không** phải thủ phạm chính của kết quả âm 2026.
- **Thay đổi:** VN-Index > MA50 → chỉ tất toán sau 7 phiên nếu lệnh **đang lỗ** (< 0%); VN-Index ≤ MA50 hoặc thiếu dữ liệu → giữ nguyên 7 phiên & < 3%. Dùng chung cho sổ cái live, `gate_replay` và `walk_forward` (`src/risk_engine/time_stop.py`).
- **Kết quả (ADR-024 → ADR-036):** IS 2024–25: NAV −4.9% → +9.5%, MDD −37.6% → −30.3%, Win TP1 17.8% → 23.1%. OOS 2026: NAV −31.6% → −31.0%, MDD −37.7% → −36.7%, Win TP1 14.5% → 15.9%, **PnL/lệnh −1.30% → −1.41%** (xấu hơn 0.11 điểm %). Ngày 07/12/2026 VN-Index (1657.8) dưới MA50 (1720.2) nên hành vi live chưa đổi.
- **Vận hành:** Log `Time-stop ADR-036: VN-Index tren/duoi MA50 -> luat …`. Quay lui: Repository variable `NEIRO_TIME_STOP_POLICY=legacy`. Tái lập số liệu: `python -m src.backtesting.gate_replay --real-data --compare-time-stop`. Chi tiết tại [`docs/decisions/ADR-036-regime-aware-time-stop.md`](docs/decisions/ADR-036-regime-aware-time-stop.md).

### 4.27. Trượt Giá Theo Lệnh Nhỏ Lẻ Thật (ADR-037 — Accepted)
- **Vấn đề (F-8):** Trượt giá in trong báo cáo được tính cho lệnh quỹ 10% ADV20 nên mọi mã đều ≈ 0.88% (hằng số), trong khi hệ thống khuyên lệnh nhỏ lẻ NAV 100 triệu (100–2.200 cp, ≤ 0.2% ADV20).
- **Bằng chứng thật:** Đi sổ lệnh VPS 3 bước giá cho 104 mã (ADTV20 ≥ 10 tỷ): chi phí thật 1 chiều TB 0.178%, trung vị 0.145%. Công thức cũ sai TB 0.707 điểm %; công thức mới sai 0.057 điểm %, 90% mã lệch ≤ ±0.10 điểm %.
- **Thay đổi:** `Trượt giá lẻ = ½ bước giá / giá + 2.5 × (KL lệnh nhỏ lẻ / ADV20)^0.6` (HOSE 10/50/100đ, HNX/UPCoM 100đ); KL lệnh = đúng `calculate_retail_t25_position_size(100tr)`. Báo cáo ghi `Sức chứa quỹ (10% ADV20): N cp | Trượt giá lệnh nhỏ lẻ (M cp): ~x%`.
- **Không đổi:** cổng MUA/WATCHLIST, xếp hạng, SL/TP, time-stop. Feature ML `slippage_est_pct_t0` đổi nghĩa từ 07/12/2026 (dòng cũ ≈ 0.88 hằng số, không sửa lịch sử). Chi tiết tại [`docs/decisions/ADR-037-retail-order-slippage-estimate.md`](docs/decisions/ADR-037-retail-order-slippage-estimate.md).

### 4.28. Mỗi Khung Chỉ Quét Một Lần Dù Nhiều Nguồn Kích Hoạt (ADR-038 — Accepted)
- **Vấn đề (P1-6):** Nguồn ngoài (`workflow_dispatch` :15/:45) và GitHub schedule (trễ 0–8 tiếng) cùng kích hoạt workflow quét → 19 lần quét trùng cách nhau < 20 phút trong 20 ngày, ghi 2 snapshot vào sổ xếp hạng. Nếu redeploy Cloudflare Worker (:18/:48) thì gần như mọi lần quét đều bị nhân đôi.
- **Bằng chứng thật:** Mô phỏng 8 phương án trên 413 lần kích hoạt thật (10/11 → 07/12/2026). Chọn "bỏ qua nếu lần quét trước bắt đầu < 20 phút" (95/100): trùng 5,5% → 0%, thêm Worker vẫn 0 trùng, độ phủ mốc giữ 99,6%.
- **Vận hành:** Mốc lưu ở `data/last_scan.json` (commit cùng sổ cái); log `Bo qua phien quet: da quet luc HH:MM (N phut truoc, nguon …)`. Quét lại ngay: chạy tay `workflow_dispatch` với `force = true`. Chi tiết tại [`docs/decisions/ADR-038-single-scan-per-slot-across-triggers.md`](docs/decisions/ADR-038-single-scan-per-slot-across-triggers.md).

### 4.29. Kỳ Vọng Âm & Công Bố Hiệu Quả Thực Tế (ADR-039 — Accepted)
- **Sổ cái thật (95 lệnh đã đóng, T0 26/10–25/11/2026):** PnL chuẩn hóa theo giá thoát TB **−3,23%/lệnh** (KTC 95% −4,00…−2,46%), có lãi 14,7%, cắt lỗ 73,7%.
- **Nghiên cứu 14 phương án trên 27.182 lệnh MUA replay (OHLCV Entrade, chọn trên IS 2024–25, kiểm trên OOS 2026):** không phương án nào có kỳ vọng OOS dương — nới SL 2–3 ATR, lọc xu hướng VN-Index MA50/MA200, sức mạnh tương đối, Chandelier trailing đều âm với KTC 95% dưới 0. Chandelier tốt nhất IS (+0,21%) nhưng tệ nhất OOS (−2,22%) → overfit. VN-Index mua & giữ 2024–25: +57,7%.
- **Quyết định:** không đổi luật giao dịch; dashboard, báo cáo Markdown và scorecard luôn hiện dải công bố hiệu quả thực tế tính tự động từ sổ cái (`src/risk_engine/track_record.py`) — đỏ "CHƯA DƯƠNG … KHÔNG phải khuyến nghị đầu tư" cho tới khi có ≥ 100 lệnh và cận dưới KTC 95% > 0.
- **Module chạy live vs chưa:**

| Thành phần | Live? |
| :--- | :--- |
| Tín hiệu Fialda Expert, IBD Composite, RS 1M, Acc/Diss, RRG, khối ngoại / tự doanh | ✅ chấm điểm & xếp hạng |
| Volume Profile nến ngày (POC/VAL), ATR, ADTV20 | ✅ cổng lọc & SL |
| EPS TTM < 0, CAMEL ngân hàng | ✅ cổng chặn |
| Piotroski F-Score | ⚠️ chỉ hiển thị (lấy từ Fialda), không chấm điểm |
| `calculate_piotroski_score`, `valuation.py` (P/E–P/B phân vị), `order_flow.py` (OFI), `update_trailing_stop` (Chandelier), `calculate_portfolio_beta_hedge` (VN30F1M) | ❌ không được luồng quét gọi |

  Chi tiết tại [`docs/decisions/ADR-039-negative-expectancy-study-and-live-track-record-disclosure.md`](docs/decisions/ADR-039-negative-expectancy-study-and-live-track-record-disclosure.md).

### 4.30. Khép Lại Đợt Rà Soát 07/12/2026 (ADR-040 — Accepted)
- **Tách `fialda_scanner.py` (P3):** cổng giờ quét & chống quét trùng → `src/collector/scan_guard.py`; định dạng báo cáo Terminal/Markdown → `src/collector/scan_report.py`. `fialda_scanner` vẫn re-export mọi tên cũ, không đổi hành vi.
- **Không commit HTML dashboard vào `main` nữa:** `exports/index.html`, `exports/404.html` bỏ khỏi git (trang công khai deploy từ nhánh `gh-pages`, workflow đã không commit từ ADR-033).
- **Trạng thái biên bản:** mọi mục P0/P1/P2/F-1…F-11 đã xử lý qua ADR-032 → ADR-039; việc còn lại chỉ chủ dự án tự làm được (đổi mật khẩu Fialda, xóa log Actions cũ, redeploy Worker). Chi tiết tại [`docs/decisions/ADR-040-audit-closeout-scanner-split-and-untracked-exports.md`](docs/decisions/ADR-040-audit-closeout-scanner-split-and-untracked-exports.md).

### 4.31. Multi-Host Failover & `appId` Cho Fialda VIP API (ADR-041 — Accepted)
- **Nguyên nhân gián đoạn 14–15/12/2026:** `v2papi.fialda.com` (`183.81.35.177:443`) timeout khiến scanner rơi về chế độ dự phòng (`TOP 0`).
- **Khắc phục:** `FialdaScanner` tự động luân chuyển qua cụm máy chủ Fialda WebTerminal đang hoạt động (`fwtapi3.fialda.com` → `fwtapi4.fialda.com` → `v2papi.fialda.com`) và gửi kèm `appId` khi xác thực `/api/TokenAuth/Authenticate`. Chi tiết tại [`docs/decisions/ADR-041-fialda-api-failover-and-appid.md`](docs/decisions/ADR-041-fialda-api-failover-and-appid.md).

