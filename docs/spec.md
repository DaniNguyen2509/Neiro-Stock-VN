# Spec: Neiro-Stock-VN - Quantitative & Fundamental Trading System (Quantamental)

## 1. Objective & Vision

Xây dựng hệ thống định lượng dòng tiền (Order Flow & Microstructure), sức khỏe tài chính doanh nghiệp (Fundamental Screening) và vĩ mô luân chuyển ngành (Sector Rotation) dành riêng cho **Thị trường Chứng khoán Việt Nam (HOSE, HNX, UPCoM & Phái sinh VN30F1M)**:

1. **Bản chất khác biệt giữa Gold (Neiro-Quant) và TTCK Việt Nam (Neiro-Stock-VN):**
   - **Thị trường Vàng (XAUUSD / CME GC Futures):** Thị trường tài chính toàn cầu 24/5, thanh khoản hàng nghìn tỷ USD, chuỗi quyền chọn CME cực sâu (Options Greeks, Gamma Squeeze, Zero Gamma Flip $S^*$, Delta Hedging của Dealer). T+0 tức thì, đòn bẩy cao, hai chiều Long/Short tự do, không có biên độ trần/sàn.
   - **Thị trường Chứng khoán Việt Nam:**
     - **Chưa có Options đơn lẻ cho từng cổ phiếu**, chỉ có HĐTL VN30 (VN30F1M) và Chứng quyền có bảo đảm (Covered Warrants do CTCK phát hành).
     - **Biên độ dao động cố định:** HOSE $\pm 7\%$, HNX $\pm 10\%$, UPCoM $\pm 15\%$, VN30F1M $\pm 7\%$.
     - **Chu kỳ thanh toán T+2.5 / T+1.5:** Mua T+0 thì chiều T+1.5 hoặc T+2 cổ phiếu mới về tài khoản để bán được. Do đó, rủi ro "kẹp hàng" không thể cắt lỗ ngay trong phiên là yếu tố sống còn.
     - **Cấu trúc phiên đặc thù:** Phiên mở cửa ATO (09:00 - 09:15), Khớp lệnh liên tục, Phiên đóng cửa ATC (14:30 - 14:45). Phiên ATC là nơi các Quỹ và Market Makers tạo đột biến thanh khoản và giá đóng cửa phiên.
     - **Cơ cấu nhà đầu tư:** Cá nhân nhỏ lẻ (Retail) chiếm $80\% - 85\%$ thanh khoản toàn thị trường $\rightarrow$ Dễ xuất hiện tâm lý FOMO cực độ hoặc hoảng loạn bán tháo diện rộng; Khối ngoại (Foreign) và Tự doanh (Proprietary Trading) giữ vai trò dẫn dắt xu hướng định chế.

2. **Mục tiêu Quantamental của Neiro-Stock-VN:**
   - **Định lượng Cơ bản (Fundamental Quant):** Loại bỏ việc đọc báo cáo tài chính thủ công bằng mô hình chấm điểm tự động Piotroski F-Score (0-9), tăng trưởng lợi nhuận cốt lõi (Core EBIT, EPS), kiểm tra chất lượng dòng tiền hoạt động kinh doanh ($CFO / Net Income > 1.0$), và định giá phân vị lịch sử 3-5 năm (P/E & P/B Historical Percentile Bands).
   - **Cấu trúc Vi mô & Dòng tiền (Microstructure & Order Flow):** Tái tạo bản đồ thanh khoản Volume Profile (POC, HVN, LVN / Air Pockets) cho từng mã cổ phiếu và VN-Index; đo lường áp lực khớp lệnh chủ động (Order Flow Imbalance - OFI) và theo dõi sát dấu chân Cá mập (lệnh thỏa thuận, lệnh khớp lô lớn $\ge 100,000$ cp, mua/bán ròng của Khối ngoại & Tự doanh).
   - **Định lượng Phái sinh & Phòng hộ (Derivatives Basis & Hedging):** Giám sát độ lệch Basis ($VN30F1M - VN30 Index$), nhận diện thời điểm ép trụ đáo hạn phái sinh và kích hoạt công cụ Short VN30F1M để phòng hộ danh mục cơ sở trước các cú sập bất ngờ trong chu kỳ T+2.5.
   - **Luân chuyển ngành (Sector Rotation - RRG):** Phân tích tương quan sức mạnh giá ($RS\text{-Ratio}$) và gia tốc ($RS\text{-Momentum}$) của 12 nhóm ngành chính (Ngân hàng, Bất động sản, Thép, Chứng khoán, Bán lẻ, Hóa chất, Dầu khí, Đầu tư công...) để nhận diện ngành dẫn dắt (Leading Sector).
   - **Bảng điều khiển tác chiến trực quan (Tactical HUD Terminal):** Xuất bản báo cáo tương tác định lượng trên giao diện Web Plotly Dark Mode, hỗ trợ nhà đầu tư ra quyết định chính xác trong 30 giây.

---

## 2. Tech Stack

| Layer | Công nghệ | Vai trò & Trách nhiệm |
|---|---|---|
| **Quant Core** | Python 3.12+ | Lõi tính toán phân vị, F-Score, Volume Profile, RRG, Risk Sizing |
| **Data Ingestion** | Requests / HTTPX / Playwright | Thu thập dữ liệu BCTC, Sổ lệnh L2, Khối ngoại, Tự doanh, VN30F1M |
| **Data Processing** | Pandas / NumPy / SciPy | Xử lý chuỗi thời gian OHLCV, tính phân vị và ma trận xoay ngành |
| **Tactical Dashboard** | Plotly HTML (Dark Mode) | Giao diện Web tương tác hiển thị Volume Profile, Screener, RRG |
| **Testing & Quality** | Pytest / Ruff | Kiểm thử unit test toán học và chuẩn hóa mã nguồn tự động |

---

## 3. Commands

```bash
# Cài đặt môi trường ảo và thư viện
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Chạy toàn bộ bộ kiểm thử Unit & Integration Tests
python -m pytest tests/ -v --tb=short

# Kiểm tra cú pháp và định dạng mã nguồn (Lint & Format)
python -m ruff check src/ tests/
python -m ruff format src/ tests/

# Chạy bộ lọc Quantamental Cổ phiếu (Fundamental Screener)
python -m src.fundamental_engine.screener --top 20

# Tính toán Volume Profile & Vùng thanh khoản cho mã cổ phiếu (ví dụ HPG, SSI, VCB)
python -m src.microstructure_engine.volume_profile --symbol HPG --bins 50

# Chạy phân tích Luân chuyển dòng tiền ngành (RRG Rotation)
python -m src.sector_engine.rrg_rotation --benchmark VNINDEX

# Quét tự động Top 5 Siêu cổ phiếu chân sóng (Fialda VIP Expert & Order Flow Harvester)
python -m src.collector.fialda_scanner

# Xuất bản Dashboard Bảng điều khiển Tác chiến VN-Stock (Plotly Dark Mode)
python -m src.hud.terminal --output exports/vn_stock_terminal.html
```

---

## 4. Project Structure

```
Neiro-Stock-VN/
├── .github/workflows/            # CI/CD & Tự động hóa tác chiến 24/7 trên Cloud
│   ├── ci.yml                    # Quality Gate tự động: Pytest & Zero-Waste Check
│   └── scanner_and_pages.yml     # Quét Top 20 & CAMEL tự động định kỳ 30 phút/lần & Deploy GitHub Pages
├── .agents/skills/               # 24 bộ kỹ năng chuẩn mực cho AI Agents
├── docs/
│   ├── spec.md                   # Bản đặc tả kỹ thuật hệ thống Quantamental VN
│   ├── architecture.md           # Kiến trúc dữ liệu và luồng thực thi tổng thể
│   ├── thuat_ngu_quant_vn.md     # Từ điển thuật ngữ Quantamental & Vi cấu trúc TTCK VN
│   ├── TRADER_PLAYBOOK_VN.md     # Cẩm nang tác chiến thực chiến cho Trader / Quỹ
│   ├── google_sheets_setup.md    # Hướng dẫn thiết lập Google Sheets, Looker Studio & ML
│   └── decisions/                # Architecture Decision Records (ADRs: ADR-001 -> ADR-018)
│       ├── ADR-001-quantamental-foundations-for-vn-equities.md
│       ├── ADR-002-fialda-vip-expert-automated-scanner.md
│       ├── ADR-003-liquidity-and-portfolio-capacity-sizer.md
│       ├── ADR-004-walk-forward-backtest-engine-t25.md
│       ├── ADR-005-resilient-realtime-pricing-and-public-fallback.md
│       ├── ADR-006-dynamic-trailing-stop-t25-and-ranking-history.md
│       ├── ADR-007-credential-sanitization-ci-hardening-and-scheduler-consolidation.md
│       ├── ADR-008-client-auto-reload-live-countdown-and-scheduling-mechanics.md
│       ├── ADR-009-background-anti-fomo-signal-ledger-and-chasing-prevention.md
│       ├── ADR-010-live-dynamic-price-polling-5min-cadence.md
│       ├── ADR-011-online-signal-ledger-and-ml-dataset-pipeline.md
│       ├── ADR-012-realtime-dashboard-synchronization-and-live-ticker.md
│       ├── ADR-013-multi-layer-dashboard-audit-and-column-domain-verification.md
│       ├── ADR-014-comprehensive-qa-audit-and-systemic-bug-remediation.md
│       ├── ADR-015-dashboard-freeze-diagnosis-scheduler-decollision-and-client-resilience.md
│       ├── ADR-016-external-cron-dispatch-resilience.md
│       ├── ADR-016B-vps-datafeed-unsigned-percentage-sign-fix-and-color-synchronization.md
│       ├── ADR-017-retail-t25-anti-chasing-and-risk-remediation-plan.md
│       ├── ADR-018-api-crawling-resilience-and-schema-alignment.md
│       └── ADR-025-dual-foreign-flow-top-vs-market-divergence.md
├── src/
│   ├── collector/                # Thu thập dữ liệu TTCK Việt Nam
│   │   ├── __init__.py
│   │   ├── data_loader.py        # Ingestion, cache & chuẩn hóa dữ liệu OHLCV / BCTC
│   │   ├── vn_market_client.py   # Client kết nối dữ liệu thị trường (Cơ sở, Phái sinh, Khối ngoại)
│   │   ├── fialda_scanner.py     # Harvester Fialda VIP Expert, AI signals, RRG & Top 5 Rockets
│   │   ├── ranking_history.py    # Lưu snapshot thứ hạng chuỗi thời gian, tính Delta Rank & Top Movers
│   │   └── google_sheets_client.py # Đồng bộ sổ cái trực tuyến qua Google Apps Script Webhook (ADR-011)
│   ├── fundamental_engine/       # Lõi lọc cơ bản định lượng
│   │   ├── __init__.py
│   │   ├── screener.py           # Bộ lọc CANSLIM, Piotroski F-score, CFO/NI
│   │   ├── banking_quant.py      # Mô hình CAMEL & Basel II/III (CAR, NPL, LLR, CIR, CASA, NIM, LDR)
│   │   └── valuation.py          # Định giá phân vị lịch sử PE/PB Banding
│   ├── microstructure_engine/    # Cấu trúc vi mô sổ lệnh & Khối lượng
│   │   ├── __init__.py
│   │   ├── volume_profile.py     # Volume Profile (POC, HVN, LVN / Air Pockets)
│   │   ├── order_flow.py         # Order Flow Imbalance (OFI), Lệnh lớn cá mập
│   │   └── basis_tracker.py      # Giám sát chênh lệch Basis VN30F1M vs VN30
│   ├── sector_engine/            # Vĩ mô & Luân chuyển dòng tiền ngành
│   │   ├── __init__.py
│   │   ├── rrg_rotation.py       # Relative Rotation Graph (RS-Ratio, RS-Momentum)
│   │   └── market_breadth.py     # Độ rộng thị trường (% trên MA, Advance-Decline)
│   ├── risk_engine/              # Quản trị rủi ro & Vị thế T+2.5
│   │   ├── __init__.py
│   │   ├── position_sizer.py     # Tính toán tỷ trọng theo Volatility ATR(14)
│   │   ├── t25_manager.py        # Quản lý vòng quay hàng sẵn T+0 & Margin Buffer
│   │   ├── liquidity_sizer.py    # Bộ lọc ADTV20, Sức chứa danh mục & Trượt giá phi tuyến
│   │   ├── trailing_stop.py      # Initial SL, Chandelier Exit, Break-even 1.5R/2R & T+2.5 Exposure
│   │   └── signal_tracker.py     # Sổ cái tín hiệu ngầm, Neo mốc giá gốc T0, Chống mua đuổi & ML (ADR-009/011)
│   ├── backtesting/              # Module Kiểm định Quá khứ Walk-Forward T+2.5
│   │   ├── __init__.py
│   │   ├── models.py             # Data models: Exchange, PriceBand, Position, TradeRecord
│   │   ├── engine.py             # Lõi T25BacktestEngine: Queue T+2.5, Phí/Thuế, Trần/Sàn
│   │   ├── metrics.py            # Suite toán học: Sharpe, Sortino, MDD, CAGR, WinRate, PF
│   │   ├── point_in_time.py      # PIT Engine: Khắc phục triệt để Point-in-Time bias của BCTC
│   │   ├── historical_data.py    # Dataset chuẩn 2021-2026 cho VN30 & VNINDEX Benchmark
│   │   └── walk_forward.py       # Điều phối kiểm định In-Sample vs Out-of-Sample & tính WFE
│   └── hud/                      # Giao diện Tactical Terminal
│       ├── __init__.py
│       └── terminal.py           # Sinh Terminal tương tác đa tab, Widget Lịch sử Rank & Top 20
├── data/                         # Dữ liệu mẫu benchmark, ranking_history.jsonl, active_signals.jsonl, ml_signals_dataset.csv
├── exports/                      # File HTML Terminal và báo cáo định lượng xuất bản (GitHub Pages)
├── reports/                      # Báo cáo kết quả quét Top 5 mới nhất (latest_scan.md)
├── tests/                        # 100% Automated Unit Tests cho từng công thức toán
├── AGENTS.md / GEMINI.md         # Quy tắc kích hoạt Skill & Luật bất di bất dịch
├── requirements.txt              # Danh sách thư viện Python phụ thuộc
├── pyproject.toml                # Cấu hình dự án & công cụ kiểm tra Ruff
└── README.md                     # Hướng dẫn tổng quan & Bắt đầu nhanh
```

---

## 5. Code Style & Standards

- **Quy chuẩn đặt tên:** `snake_case` cho hàm và biến, `PascalCase` cho Classes và DataModels.
- **Type Annotations:** Bắt buộc type hints trên mọi hàm public (dùng `typing` hoặc Python 3.12+ native union `|`).
- **Tài liệu hàm (Docstrings):** Chuẩn Google Style, giải thích rõ `Args:`, `Returns:`, và ý nghĩa kinh tế định lượng.
- **Zero-Warning Tolerance:** Mã nguồn phải vượt qua `ruff check` và `ruff format` không có cảnh báo nào.

---

## 6. Testing Strategy

- **Toán học bất biến (Math Invariants):** Mọi công thức (Piotroski F-Score, Volume Profile POC, Basis Spread, RRG Vectors, ATR Sizing) đều phải có Unit Test độc lập kiểm tra giá trị biên.
- **Dữ liệu giả lập kiểm chuẩn (Mock Benchmark Data):** Mọi test đều chạy trên mock data chuẩn trong bộ nhớ, không phụ thuộc vào kết nối mạng bên ngoài, đảm bảo test chạy dưới 5 giây.

---

## 7. Boundaries (Giới hạn hoạt động)

- **Luôn luôn làm (Always):** Chạy `pytest` trước khi commit; kiểm tra tính toán T+2.5 trong mọi logic mua bán; dọn dẹp bộ nhớ RAM và tệp tạm thời.
- **Hỏi ý kiến trước (Ask First):** Thêm thư viện nặng bên thứ 3; thay đổi công thức tính F-Score hoặc các ngưỡng phân loại HVN/LVN.
- **Tuyệt đối cấm (Never):** Dùng các chỉ báo trễ đơn lẻ (RSI/MACD) để dự đoán đỉnh đáy; bỏ qua chu kỳ thanh toán T+2.5; xả file rác vượt quá dung lượng 15MB của dự án.

---

## 8. Kiến trúc Lý thuyết & Công thức Toán học (6-Tier Quantamental Engine)

### Tier 1: Quantitative Fundamental Screening (Chất Lượng Doanh Nghiệp)

#### 1. Mô hình Piotroski F-Score (Thang điểm 0 - 9)
Đánh giá sức khỏe tài chính tổng thể của doanh nghiệp qua 3 nhóm tiêu chí:
1. **Khả năng sinh lời (Profitability):**
   - $F_1 = 1$ nếu $ROA_t > 0$, ngược lại $0$.
   - $F_2 = 1$ nếu Dòng tiền hoạt động kinh doanh $CFO_t > 0$, ngược lại $0$.
   - $F_3 = 1$ nếu $\Delta ROA = ROA_t - ROA_{t-1} > 0$, ngược lại $0$.
   - $F_4 = 1$ nếu Chất lượng lợi nhuận $CFO_t > Net Income_t$ (Accrual âm: tiền thật cao hơn lãi trên sổ sách), ngược lại $0$.
2. **Đòn bẩy tài chính & Thanh khoản (Leverage & Liquidity):**
   - $F_5 = 1$ nếu Nợ vay dài hạn giảm $\Delta Leverage = LongTermDebt_t - LongTermDebt_{t-1} < 0$, ngược lại $0$.
   - $F_6 = 1$ nếu Tỷ số thanh toán hiện hành tăng $\Delta CurrentRatio = CR_t - CR_{t-1} > 0$, ngược lại $0$.
   - $F_7 = 1$ nếu Số lượng cổ phiếu lưu hành không bị pha loãng $\Delta Shares \le 0$, ngược lại $0$.
3. **Hiệu quả hoạt động (Operating Efficiency):**
   - $F_8 = 1$ nếu Biên lợi nhuận gộp tăng $\Delta GrossMargin = GM_t - GM_{t-1} > 0$, ngược lại $0$.
   - $F_9 = 1$ nếu Vòng quay tài sản tăng $\Delta AssetTurnover = ATO_t - ATO_{t-1} > 0$, ngược lại $0$.

$$\text{F-Score} = \sum_{i=1}^9 F_i$$
- **F-Score $\ge 7$:** Cổ phiếu đạt tiêu chuẩn tài chính định chế xuất sắc.
- **F-Score $\le 3$:** Rủi ro cao về thao túng BCTC hoặc suy kiệt thanh khoản $\rightarrow$ Loại khỏi danh mục.

#### 2. Định giá Phân Vị Lịch Sử (Historical Valuation Percentile Banding)
Thay vì dùng P/E hoặc P/B cố định, tính phân vị tích lũy của P/E hiện tại so với dữ liệu 3 năm (750 phiên giao dịch):
$$\text{Percentile}(P/E) = \frac{\text{Số phiên có } (P/E)_i \le (P/E)_{\text{hiện tại}}}{N} \times 100\%$$
- **Percentile $< 20\%$:** Vùng định giá rẻ hiếm có (Undervalued Value Zone).
- **Percentile $> 80\%$:** Vùng định giá quá nóng (Overheated Valuation Bubble).

---

### Tier 2: Market Microstructure & Order Flow (Cấu Trúc Vi Mô Sổ Lệnh)

#### 1. Volume Profile tại từng mức giá (Volume at Price - VAP)
Chia dải giá của cổ phiếu thành $N$ Price Bins:
- **Point of Control (POC):** Mức giá có khối lượng giao dịch tích lũy lớn nhất:
  $$POC = \arg\max_k (\text{Volume}_k)$$
- **Value Area (VA):** Vùng giá tập trung $70\%$ tổng khối lượng giao dịch trong chu kỳ:
  $$\sum_{k \in VA} \text{Volume}_k \ge 0.70 \times \text{Total Volume}$$
  Xác định $VAH$ (Value Area High) và $VAL$ (Value Area Low).
- **High Volume Nodes (HVN - Thành trì phòng thủ):** Các mức giá có Volume đột biến $\ge 1.5 \times \text{MA(Volume Bins)}$, nơi diễn ra sự hấp thụ (Absorption) và tích lũy của Big Boys.
- **Low Volume Nodes / Air Pockets (LVN - Vùng chân không thanh khoản):** Các mức giá có Volume $< 0.4 \times \text{MA(Volume Bins)}$, nơi giá sẽ trôi cực nhanh (Slicing Runner / Gap) mà không gặp lực cản.

#### 2. Order Flow Imbalance (OFI - Áp lực Khớp Lệnh Chủ Động)
Đo lường mức độ chênh lệch giữa lệnh Mua chủ động (ăn thẳng vào dư bán) và Bán chủ động (xả thẳng vào dư mua):
$$OFI = \frac{\text{Volume}_{\text{Mua chủ động}} - \text{Volume}_{\text{Bán chủ động}}}{\text{Volume}_{\text{Mua chủ động}} + \text{Volume}_{\text{Bán chủ động}}}$$
- $OFI > +0.30$: Áp lực gom hàng chủ động quyết liệt của dòng tiền lớn (Aggressive Buying).
- $OFI < -0.30$: Áp lực bán tháo xả hàng chủ động (Aggressive Selling).

---

### Tier 3: Institutional Smart Money Tracking (Dòng Tiền Cá Mập)

Theo dõi sự dịch chuyển vị thế của 3 khối nhà đầu tư lớn tại TTCK Việt Nam:
1. **Khối ngoại (Foreign Net Flow):**
   $$\Delta \text{Foreign}_t = \text{BuyValue}_{\text{Foreign}} - \text{SellValue}_{\text{Foreign}}$$
2. **Khối Tự Doanh CTCK (Proprietary Trading Flow):**
   $$\Delta \text{Prop}_t = \text{BuyValue}_{\text{Prop}} - \text{SellValue}_{\text{Prop}}$$
3. **Chỉ số Phân kỳ Dòng tiền (Smart Money Divergence Index - SMDI):**
   Đo lường sự bất tương xứng giữa Biến động Giá và Dòng tiền Cá mập:
   $$\text{SMDI} = \text{Sign}(\Delta \text{Price}) \times \text{Sign}(\Delta \text{Foreign} + \Delta \text{Prop})$$
   - Khi $\Delta \text{Price} < 0$ nhưng $(\Delta \text{Foreign} + \Delta \text{Prop}) > 0$ $\rightarrow$ **Smart Money Gom Hàng Trong Hoảng Loạn** (Tín hiệu tích lũy đảo chiều đáy).
   - Khi $\Delta \text{Price} > 0$ nhưng $(\Delta \text{Foreign} + \Delta \text{Prop}) < 0$ $\rightarrow$ **Kéo Giá Xả Hàng Cho Nhỏ Lẻ (Bull Trap)**.

---

### Tier 4: Derivatives VN30F1M Basis & Hedging Engine

1. **Chênh lệch Basis phái sinh:**
   $$\text{Basis} = \text{Price}_{\text{VN30F1M}} - \text{Index}_{\text{VN30}}$$
   - **Contango ($\text{Basis} > +5.0$ điểm):** Thị trường kỳ vọng tăng giá, kích thích dòng tiền Long phái sinh hoặc mở ra cơ hội Arbitrage Bán Phái Sinh - Mua Cổ phiếu Cơ sở VN30.
   - **Backwardation ($\text{Basis} < -8.0$ điểm):** Tâm lý phòng thủ, các tổ chức đang Short phái sinh mạnh để khóa danh mục cổ phiếu cơ sở; khi Basis âm quá sâu ($-15$ đến $-20$ điểm), thường xảy ra cú kéo Short Squeeze quét điểm.

2. **Hệ số Phòng Hộ Danh Mục (T+2.5 Beta Hedge Ratio):**
   Khi thị trường gãy ngưỡng hỗ trợ POC quan trọng nhưng danh mục cổ phiếu cơ sở đang bị kẹt chu kỳ T+2.5 chưa bán được, hệ thống kích hoạt lệnh Short VN30F1M phòng hộ:
   $$N_{\text{HĐ Short}} = \text{Round}\left( \frac{\text{Giá trị Danh mục} \times \beta_{\text{Danh mục}}}{\text{Price}_{\text{VN30F1M}} \times 100,000 \text{ VND}} \right)$$

---

### Tier 5: Macro & Sector Rotation Engine (Mô Hình RRG)

Sử dụng thuật toán Relative Rotation Graph (RRG) của JdK để định lượng dòng tiền luân chuyển giữa các ngành:
1. **Sức mạnh giá tương đối (RS-Ratio):**
   $$RS(i, t) = \frac{P_{\text{Ngành } i, t}}{P_{\text{VNINDEX}, t}}$$
   $$RS\text{-Ratio}(i, t) = 100 + 10 \times \left( \frac{RS(i, t) - \text{SMA}_{n}(RS)}{\sigma_{n}(RS)} \right)$$
2. **Gia tốc biến động dòng tiền (RS-Momentum):**
   $$RS\text{-Momentum}(i, t) = 100 + 10 \times \left( \frac{\Delta RS\text{-Ratio}(i, t) - \text{SMA}_{m}(\Delta RS\text{-Ratio})}{\sigma_{m}(\Delta RS\text{-Ratio})} \right)$$
3. **4 Pha Luân Chuyển Ngành:**
   - **Leading ($RS\text{-Ratio} > 100, RS\text{-Mom} > 100$):** Ngành Dẫn dắt $\rightarrow$ Tập trung $60\%$ vốn.
   - **Weakening ($RS\text{-Ratio} > 100, RS\text{-Mom} < 100$):** Ngành Suy yếu $\rightarrow$ Chốt lời từng phần.
   - **Lagging ($RS\text{-Ratio} < 100, RS\text{-Mom} < 100$):** Ngành Tụt hậu $\rightarrow$ Tuyệt đối không tham gia.
   - **Improving ($RS\text{-Ratio} < 100, RS\text{-Mom} > 100$):** Ngành Đang hồi phục $\rightarrow$ Canh giải ngân thăm dò.

---

### Tier 6: Quản Trị Rủi Ro & Vị Thế Chu Kỳ T+2.5

1. **Định lượng Tỷ trọng theo Biến động (Volatility-Targeted Sizing):**
   Áp dụng biến động biên độ thực tế 14 phiên $ATR(14)$ để xác định số lượng cổ phiếu giải ngân tối đa cho một giao dịch:
   $$\text{Max Risk VND} = \text{Tổng Vốn} \times \text{Risk\%} \quad (\text{Mặc định } 1.5\% - 2.0\%)$$
   $$\text{Khối Lượng Mua} = \text{RoundDown}\left( \frac{\text{Max Risk VND}}{k \times ATR(14)} \right)$$
   (với $k = 1.5 - 2.0$ lần ATR, tương ứng mức Stop Loss kỹ thuật).

2. **Quy tắc Rolling Inventory (Đệm Hàng Sẵn Có T+0):**
   - Chỉ giải ngân vị thế tỷ trọng lớn $\ge 20\%$ tài khoản khi tài khoản **đã có sẵn ít nhất $50\%$ khối lượng mã đó ở trạng thái T+0** (hàng đã khả dụng bán).
   - Nếu thị trường bất ngờ có biến cố Black Swan trong phiên, nhà đầu tư có thể xả ngay lượng hàng T+0 sẵn có để khóa rủi ro, vô hiệu hóa hoàn toàn bẫy kẹt hàng T+2.5.

3. **Bộ Lọc Thanh Khoản & Sức Chứa Danh Mục (Liquidity & Capacity Sizer - Quy Chuẩn Quỹ):**
   - **Bộ lọc ADTV20 (Average Daily Trading Value 20 phiên):**
     $$\text{ADTV20} = \frac{1}{20} \sum_{t=1}^{20} (\text{Close}_t \times \text{Volume}_t)$$
     - $\text{ADTV20} \ge 30.0$ tỷ VNĐ/phiên: Đạt chuẩn Quỹ Định Chế (Institutional Grade).
     - $15.0 \le \text{ADTV20} < 30.0$ tỷ VNĐ/phiên: Đạt chuẩn Biên (Borderline Liquid).
     - $\text{ADTV20} < 15.0$ tỷ VNĐ/phiên: Loại bỏ hoàn toàn khỏi danh mục để triệt tiêu rủi ro mất thanh khoản khi thị trường sập.
   - **Mô Hình Sức Chứa Danh Mục (Portfolio Capacity Model):**
     Giới hạn tỷ trọng mua tối đa của 1 vị thế không vượt quá $10\% - 15\%$ khối lượng giao dịch trung bình ngày ($ADV20 = \text{ADTV20} / \text{Price}$), làm tròn lô 100 cổ phiếu:
     $$\text{Max Shares} = \left\lfloor \frac{ADV20 \times P_{\max}}{100} \right\rfloor \times 100$$
     Đảm bảo thời gian thanh lý an toàn trong chu kỳ T+2.5: $\text{Exit Days} \le 1.0$ phiên.
   - **Mô Hình Ước Lượng Trượt Giá Phi Tuyến (Nonlinear Slippage Model):**
     $$\text{Slippage} (\%) = \text{Spread}_{\text{bid-ask}} + k \cdot \left( \frac{\text{Order Shares}}{ADV20} \right)^\alpha$$
     với $k = 2.5$, $\alpha = 0.60$ (Square-Root Market Impact Law). Tự động kích hoạt cảnh báo `CRITICAL_OVER_CAPACITY` nếu tỷ lệ tham gia $> 15\%$, và cảnh báo `HIGH_SLIPPAGE` nếu trượt giá $\ge 1.50\%$.
     Mô hình này đo **lệnh quỹ** (mặc định 10% ADV20). Trượt giá hiển thị cho nhà đầu tư nhỏ lẻ dùng công thức riêng — xem Tier 37 (ADR-037).

---

### Tier 7: Fialda VIP Expert Harvester & Tactical Terminal Live (GitHub Pages)

1. **Kết Nối Trực Tiếp API Fialda VIP:**
   - **Bảng Giá & Khớp Lệnh Real-time:** `POST /api/services/app/Common/GetStockInfos` truy xuất dữ liệu giá khớp (`currentPrice`, `lastPrice`, `highPrice`, `lowPrice`) và giá trị giao dịch ròng Khối ngoại (`totalForeignNetValue`) theo thời gian thực (đơn vị: 1,000 VND).
   - **Chỉ Số Tài Chính Định Lượng Chuẩn:** `GET /api/services/app/TechnicalAnalysis/GetFinancialHighlights?symbol={symbol}` cung cấp dữ liệu báo cáo tài chính chuẩn hóa: Piotroski F-Score (0-9), P/E, P/B, EPS, dòng tiền $CFO / Net Income$.
   - **Tín Hiệu AI Chân Sóng & Đột Biến:** `GetTinHieuChoMuaNew` và `GetTinHieuDotBienGiaTri` lọc ra các mã nén giá nền tích lũy hoặc có dòng tiền cá mập đột biến giá trị.
   - **Ma Trận Luân Chuyển Ngành RRG:** `GetRRGData` tính toán tọa độ $RS\text{-Ratio}$ và $RS\text{-Momentum}$ chuẩn xác từ Fialda Expert.

2. **Chuẩn Hóa Giao Diện Tiếng Việt & Triển Khai GitHub Pages:**
   - **Bản Địa Hóa 100% Tiếng Việt:** Toàn bộ bảng điều khiển chiến thuật (`src/hud/terminal.py`) và báo cáo quét thị trường (`reports/latest_scan.md`) sử dụng tiếng Việt chuẩn mực, giữ nguyên các ký hiệu định lượng quốc tế chuẩn (Piotroski F-Score, P/E, P/B, RRG, Basis, Stop Loss, Target, NAV, T+2.5).
   - **Triển Khai Tự Động:** Nhánh `gh-pages` được tự động cập nhật qua GitHub Actions, cung cấp giao diện trực quan 24/7 xem được trên mọi thiết bị di động tại URL: `https://daninguyen2509.github.io/Neiro-Stock-VN/`.

3. **Thống Kê Tiến Trình Báo Cáo Tài Chính 1 Cổ Phiếu / 1 Dòng (Single-Row BCTC Progression):**
   - Bảng BCTC tổng hợp kết quả kinh doanh được định dạng tinh gọn chuẩn xác: mỗi cổ phiếu biểu diễn trên đúng 1 dòng duy nhất để người dùng nắm bắt trọn vẹn gia tốc tài chính không cần cuộn trang.
   - Trục ngang thể hiện tiến trình động lượng 3 quý liên tiếp theo chiều thời gian (Cũ ➔ Mới):
     - **Tiến trình Doanh thu thuần:** $Q_{-2} \rightarrow Q_{-1} \rightarrow Q_{\text{gần nhất}}$ (đơn vị: tỷ VNĐ).
     - **Tiến trình Lợi nhuận sau thuế (LNST):** $Q_{-2} \rightarrow Q_{-1} \rightarrow Q_{\text{gần nhất}}$ (đơn vị: tỷ VNĐ).
     - **Tăng trưởng LNST QoQ:** $\frac{LNST_0 - LNST_{-1}}{|LNST_{-1}|} \times 100\%$.
     - **Biên lãi gộp quý gần nhất:** $\frac{\text{Lợi Nhuận Gộp}_0}{\text{Doanh Thu}_0} \times 100\%$.
     - **Huy hiệu động lượng trực quan:** `🚀 TĂNG TỐC 3 QUÝ`, `🔥 BÙNG NỔ LNST`, `↗ TĂNG TRƯỞNG DƯƠNG`, `↘ CHẬM LẠI`, `⚠️ LỖ RÒNG`.

---

### Tier 8: Walk-Forward Backtesting Engine T+2.5 & Phòng Vệ Thiên Lệch Định Lượng

1. **Ràng Buộc Thực Thi Chu Kỳ Thanh Toán T+2.5:**
   - Mua phiên $T$ (bar index $i$) $\rightarrow$ Cổ phiếu được gán `settle_day_index = i + 2`. Cấm bán tuyệt đối tại $T+0$ và $T+1$.
   - Chiều ngày $T+2$ hoặc từ $T+3$ trở đi: Cổ phiếu khả dụng bán (`available_shares > 0`).
2. **Kiểm Soát Biên Độ Trần / Sàn Theo Sàn Niêm Yết:**
   - HOSE: $\pm 7\%$, HNX: $\pm 10\%$, UPCoM: $\pm 15\%$.
   - Lệnh mua bị từ chối nếu giá khớp vượt trần (trắng bên bán); lệnh bán bị từ chối nếu giá khớp dưới sàn (trắng bên mua / mất thanh khoản).
3. **Khấu Trừ Thuế & Phí Giao Dịch Thực Tế:**
   - Phí mua: $0.15\%$.
   - Phí bán: $0.15\%$ phí môi giới $+ 0.10\%$ thuế TNCN bán chứng khoán $= 0.25\%$.
   - Tổng ma sát vòng quay (Round-trip drag): $0.40\%$.
4. **Bộ Phòng Vệ 4 Thiên Lệch Định Lượng (Quantamental Bias Defense):**
   - **Look-ahead Bias:** Tín hiệu tính toán cuối ngày $t$ (ATC), khớp lệnh mở cửa ATO phiên $t+1$.
   - **Point-in-Time Bias:** BCTC chỉ được đưa vào tính Piotroski F-Score / CAMEL khi $filing\_date \le as\_of\_date$ (tối thiểu 30-45 ngày sau chốt quý).
   - **Overfitting & Curve Fitting:** Đóng băng và phân tách độc lập 2 tập dữ liệu: In-Sample (2021-2023: Bullrun + Đại suy thoái 2022) và Out-of-Sample (2024-2026: Dữ liệu mù Unseen Data). Đo lường $\text{WFE} = \text{Sharpe}_{\text{OOS}} / \text{Sharpe}_{\text{IS}}$.
5. **Thước Đo Hiệu Suất Chuẩn Mực & Phân Định Trách Nhiệm:**
   - CAGR, Annualized Sharpe ($R_f = 4.5\%$), Sortino Ratio, Max Drawdown (MDD), Profit Factor, Win Rate.
   - Kết quả thực nghiệm 2021-2026: MDD hệ thống chỉ **19.10%** (so với VN-Index sập tới **44.09%** trong khủng hoảng 2022), Sharpe OOS đạt **1.77**.
   - **Phân Định Trách Nhiệm:** Module Kiểm Định Lịch Sử (`src/backtesting/`) đóng vai trò động cơ kiểm chứng định lượng nội bộ (Internal Research Engine), độc lập phục vụ nghiên cứu và kiểm thử mô hình. Giao diện Web Dashboard (`exports/index.html`) duy trì cấu trúc tác chiến liên tục (Top 20 Siêu Cổ Phiếu Chân Sóng, Định Lượng Cơ Bản, CAMEL Ngân Hàng, BCTC & Tin Tức Spotlight) để nhà đầu tư hành động nhanh nhất.

---

### Tier 9: Quản Trị Rủi Ro Động, Điểm Thoát Lệnh T+2.5 & Theo Vết Lịch Sử Xếp Hạng

1. **Ngưỡng Cắt Lỗ Cứng Ban Đầu (Initial Stop Loss):**
   - Kết hợp giữa đáy nến gần nhất (Swing Low - hỗ trợ kỹ thuật) và độ biến động ATR(14):
     $$\text{Stop Loss} = \text{clamp}\Big(\max(\text{Swing Low}, \text{Entry} - 1.5 \times \text{ATR}_{14}),\ [0.93 \times \text{Entry},\ 0.97 \times \text{Entry}]\Big)$$
   - Khống chế mức rủi ro tối thiểu $3\%$ (tránh quét râu nhiễu) và tối đa $7\%$ (tương thích biên độ sàn HOSE).
   - Xác định đơn vị rủi ro chuẩn $1R = \text{Entry} - \text{Stop Loss}$.

2. **Cơ Chế Khóa Lợi Nhuận Tự Động (Chandelier Exit & Break-Even Ratchet):**
   - **Nâng lên Hòa Vốn (Break-Even):** Khi giá tăng đạt $\ge 1.5R$, Stop Loss tự động dời lên giá vốn ($\text{Entry}$) để bảo toàn 100% tài sản, xóa bỏ hoàn toàn rủi ro đảo chiều.
   - **Chandelier Trailing Stop:** Khi giá tiếp tục lập đỉnh mới ($\text{Highest High}$), Stop Loss bám sát:
     $$\text{Trailing Stop} = \max\Big(\text{Current Stop},\ \text{Highest High} - 2.0 \times \text{ATR}_{14}\Big)$$
   - **Tính chất bất biến (Ratchet Property):** Stop Loss chỉ đơn điệu tăng, tuyệt đối không bao giờ bị hạ xuống.

3. **Tỷ Lệ Vàng Risk/Reward ($R:R \ge 1:2.5$):**
   - **TP1 (Target 1.5R):** Khuyến nghị bán chốt lời $50\%$ số lượng cổ phiếu để hiện thực hóa lợi nhuận.
   - **TP2 (Target 2.5R đến 3.0R):** Gồng lãi $50\%$ còn lại theo Trailing Stop để tối đa hóa lợi nhuận toàn bộ con sóng.

4. **Quản Trị Rủi Ro "Vùng Đóng Băng T+0 đến T+2" Cho Nhà Đầu Tư Cổ Phiếu Cơ Sở:**
   - Dành riêng cho nhà đầu tư thuần mua bán Cổ phiếu Cơ sở (Spot Equities Long-Only): không short phái sinh.
   - Dùng độ lệch Basis VN30F1M và Độ rộng thị trường làm **Rada Cảnh Báo Sớm**:
     - 🟢 **SAFE:** Basis dương, thị trường giữ trend $\rightarrow$ Mở mua bình thường.
     - 🟡 **MODERATE:** Basis phân kỳ nhẹ $\rightarrow$ Chỉ giải ngân đợt 1 (50% vị thế tại nền).
     - 🔴 **HIGH / CRITICAL:** Phái sinh bán tháo mạnh (Basis âm sâu $< -10$ điểm) $\rightarrow$ Tạm dừng mở mua mới hàng đóng băng, bán hạ tỷ trọng trên các mã sẵn có để giữ tỷ trọng tiền mặt $\ge 50\% - 60\%$.

5. **Theo Vết & Lưu Trữ Lịch Sử Xếp Hạng (Ranking History Tracker):**
   - Tự động lưu trữ chuỗi thời gian các phiên quét vào `data/ranking_history.jsonl` (áp dụng Rolling Window giữ tối đa 500 records $\sim 35\text{ KB}$, bảo đảm tiêu chuẩn Zero-Waste $< 15\text{ MB}$).
   - **Cơ chế Chống Rung Nhiễu Phiên (Session Debounce 30 phút):** Tự động phát hiện các lần quét lặp lại trong vòng 30 phút, cập nhật batch của phiên hiện tại và giữ nguyên mốc so sánh là phiên giao dịch trước đó thực sự (không bị so sánh với lần bấm nút cách đó vài chục giây), bảo đảm cột Kỳ Trước luôn ổn định và nhất quán tuyệt đối.
   - **Khiên chắn cách ly kiểm thử (Test Pollution Guard):** Tự động chặn mọi thao tác ghi dữ liệu của `pytest` thông qua cờ `PYTEST_CURRENT_TEST` đối với file dữ liệu chính thức, triệt tiêu 100% rủi ro dữ liệu mock làm sai lệch thứ hạng thật.
   - **Tính toán Biến động Thứ hạng ($\Delta Rank$) với Fallback Lịch Sử:** So sánh với phiên liền trước để tính: $\Delta Rank = \text{Rank}_{\text{cũ}} - \text{Rank}_{\text{mới}}$ (`↗ +N` thăng hạng, `↘ -N` tụt hạng, `=` giữ hạng). Nếu mã tạm rớt khỏi Top 20 ở phiên liền trước nhưng đã từng xuất hiện trong lịch sử, tự động fallback so sánh với lần xuất hiện cuối cùng thay vì gán nhãn `🆕 MỚI` gây hiểu lầm. Chỉ hiển thị `🆕 MỚI` cho mã chưa bao giờ xuất hiện trong bất kỳ phiên quét nào trước đó.
   - **Bố cục 15 cột tinh gọn trên Dashboard & Báo cáo:** Hiển thị trực quan cột `Kỳ Trước` (`#cũ +N` / `MỚI`) ở cột cuối cùng trên bảng Top 20; phân tách mạch lạc các cột `Thanh Khoản (ADTV)`, `Chuẩn Quỹ (Lô Max/Trượt)`, `Điểm IBD Composite`, và `Tích Luỹ (A-E)` để hiển thị trực quan, vừa vặn 100% màn hình, không cần cuộn ngang.

---

### Tier 10: Chuẩn Hóa Chuỗi Xác Thực API, Khắc Phục CI Quality Gate & Tối Ưu Hóa Bộ Lập Lịch Tự Động (ADR-007)

1. **Chuẩn Hóa Bí Mật & Chống Nhiễu Chuỗi Môi Trường (Credential Sanitization):**
   - Loại bỏ tự động toàn bộ ký tự khoảng trắng thừa, dấu xuống dòng ẩn (`\r\n`), và dấu ngoặc kép bọc ngoài từ biến môi trường `FIALDA_USERNAME` và `FIALDA_PASSWORD`.
   - Ngăn chặn hoàn toàn lỗi xác thực giả `HTTP 500: Email hoặc mật khẩu không chính xác` do thao tác copy-paste trên giao diện đám mây GitHub Secrets.
   - Cơ chế chẩn đoán an toàn (Masked Diagnostics): Ghi nhận độ dài chuỗi và ký tự đầu/cuối của thông tin xác thực trên log console nhằm hỗ trợ gỡ lỗi tức thì mà không làm rò rỉ mật khẩu.

2. **Cơ Chế Đèn Báo Dữ Liệu & Fallback Dự Phòng Thông Minh:**
   - Khi kết nối Fialda VIP API thành công: Bật huy hiệu xanh `🟢 DỮ LIỆU: REAL-TIME FIALDA PRO API`.
   - Khi kết nối Fialda VIP gặp sự cố (mạng, hết hạn phiên hoặc sai thông tin xác thực): Hệ thống tự động in cảnh báo chi tiết, chuyển sang chế độ dự phòng an toàn `🟡 CHẾ ĐỘ DỰ PHÒNG: BẢNG GIÁ ENTRADE/DNSE PUBLIC` kèm thông báo trạng thái `⚠️ Fialda VIP gián đoạn - Đang tự động bảo vệ tín hiệu bằng nguồn dự phòng` để duy trì báo cáo và dashboard liên tục 24/7.

3. **Tương Thích Ngược & Đảm Bảo Chất Lượng CI Quality Gate:**
   - Chuẩn hóa khai báo Type Hinting cross-platform trên module Walk-Forward Backtesting (`src/backtesting/walk_forward.py`), giải quyết triệt để lỗi `NameError: name 'Any' is not defined` trên môi trường runtime Python 3.12 (Linux runner).
   - Duy trì tỷ lệ pass 100% cho 75 unit tests toán học định lượng và kiểm soát dung lượng repository dưới 15MB theo quy định Zero-Waste Mandate.

4. **Tối Ưu Hóa Bộ Lập Lịch Cron Chuẩn POSIX (`scanner_and_pages.yml`):**
   - Hợp nhất các mốc quét thành 5 biểu thức chuẩn POSIX (`15,45 2,3,4 * * 1-5`, `15,45 6,7 * * 1-5`, `5 8 * * 1-5`, `30 10 * * 1-5`, `0 12 * * 1-5`).
   - Tối ưu hóa chu kỳ quét tự động trong phiên giao dịch HOSE/HNX, bổ sung mốc 17:30 (bắt trọn Tự doanh sớm) và 19:00 (EOD Final Smart Money khóa băng toàn diện Tự doanh + Ngoại ròng + Phái sinh VSDC), loại bỏ hiện tượng nghẽn hàng đợi (queue starvation) của bộ điều phối GitHub Actions Scheduler.

---

### Tier 11: Tự Động Làm Mới Dashboard Trực Tuyến & Đồng Bộ Thời Gian Thực (Client Auto-Reload & Live Countdown Timer)

1. **Cơ Chế Tự Động Nạp Lại Trình Duyệt (Browser Client-Side Auto-Reload):**
   - Loại bỏ hoàn toàn sự phụ thuộc vào thao tác bấm phím F5 thủ công của người dùng khi theo dõi Dashboard trên máy tính hoặc điện thoại di động.
   - Tích hợp bộ đếm ngược thời gian thực (`Live Countdown Timer`) 60 giây hiển thị trực quan tại góc trên bên phải thanh Header (`🔄 Tự làm mới: 60s`).
   - Cung cấp nút thao tác tức thì `⚡ Tải lại ngay` cho phép người dùng chủ động nạp lại trang bất cứ lúc nào.
   - Cơ chế nạp lại chống lưu đệm trình duyệt (Cache-Busting Reload): Tự động gán tham số truy vấn thời gian thực `_t=Date.now()` khi tải lại, buộc trình duyệt luôn lấy phiên bản HTML mới nhất vừa được xuất bản từ CDN GitHub Pages.
   - Thẻ `<meta http-equiv="refresh" content="180">` đóng vai trò dự phòng an toàn (safe fallback) nếu trình duyệt chặn thực thi JavaScript.

2. **Hiển Thị Thời Gian Quét Thời Gian Thực (Scan Timestamping):**
   - Đóng dấu thời gian quét cụ thể theo múi giờ Việt Nam (UTC+7) trên thanh Header: `🕒 Cập nhật: HH:MM:SS • DD/MM/YYYY`.
   - Giúp nhà đầu tư định chế nhận diện tức thì độ tươi mới của dữ liệu vi cấu trúc và điểm mua bán trong phiên giao dịch.

---

### Tier 13: Cơ Chế Cập Nhật Giá Tự Động 5 Phút & Bảng Điện Tử Trực Tuyến (Live Dynamic Price Polling - ADR-010 & ADR-016B)

1. **Cập Nhật Giá Tự Động Phía Trình Duyệt (Browser Dynamic Live Ticker):**
   - Tận dụng Public Datafeed mở có hỗ trợ `Access-Control-Allow-Origin: *` từ Bảng giá VPS (`https://bgapidatafeed.vps.com.vn/getliststockdata/SYM1,SYM2,...`).
   - Cứ mỗi 30 giây hoặc ngay khi mở trang, mã JavaScript tự động truy vấn giá khớp mới nhất của toàn bộ cổ phiếu trên bảng.
   - Tự động điền giá vào các ô `class="live-price"` và đổi màu sắc đúng chuẩn Sở Giao dịch (Xanh lá / Đỏ / Tím trần / Xanh lam sàn / Vàng tham chiếu).
   - **Khử Lệch Dấu Biến Động Hai Tầng (ADR-016B):** Xử lý triệt để đặc tính trả về số dương tuyệt đối (`ot`, `changePc`) của API VPS; chuẩn hóa dấu âm cho `% Biến động` khi giá khớp thấp hơn tham chiếu, kết hợp khóa dấu tại tầng hiển thị DOM, triệt tiêu hoàn toàn lỗi nhãn `(+1.2%)` trên nền màu đỏ.
   - Hiển thị nhãn trạng thái trực tiếp: `🟢 Live VPS: HH:MM:SS (30s)` phản ánh thời điểm kéo dữ liệu mới nhất.
   - Bộ đếm ngược tự động nạp lại trang định kỳ 5 phút (`🔄 Tự làm mới: 300s`) cùng thẻ dự phòng `<meta http-equiv="refresh" content="300">`.

2. **Chế Độ Local Watcher Daemon Cho Máy Trạm:**
   - Hỗ trợ tham số dòng lệnh `--watch` và `--interval 300` trong `src/hud/terminal.py`:
     ```bash
     python -m src.hud.terminal --watch --interval 300
     ```
   - Chạy vòng lặp ngầm trên máy trạm của người dùng để liên tục cập nhật và sinh lại file HTML mỗi 5 phút.

---

### Tier 14: Sổ Nhật Ký Đề Xuất Tự Động, Ma Trận Dòng Tiền Kép & Xuất Bản ML Dataset (ADR-011)

1. **Ma Trận Dòng Tiền Kép (Dual Flow Matrix: Ngoại vs Quỹ Nội Gom):**
   - Phân loại rõ nét 4 trạng thái dòng tiền định chế nhằm giải quyết triệt để đặc thù khối ngoại bán ròng tại TTCK Việt Nam:
     - `SIEU_SONG` (🟢🟢 ĐỒNG THUẬN): Ngoại gom + Nội gom (Tích lũy hạng A/B, RRG Leading).
     - `NOI_CAN_HANG` (🟢 NỘI CÂN HÀNG): Khối ngoại bán ròng hoặc trung tính nhưng Dòng tiền Nội (Quỹ nội Dragon Capital, SSIAM, Tự doanh, Cá mập nội) hấp thụ sạch cung bán giá thấp ở chân sóng.
     - `NGOAI_DO_GIA` (🔵 NGOẠI ĐỠ GIÁ): Ngoại gom đỡ chỉ số khi dòng tiền nội chưa sẵn sàng.
     - `RUI_RO_XA` (🔴 RỦI RO PHÂN PHỐI): Cả hai bên cùng thoái vốn (Phân phối hạng D/E, RRG Lagging).
   - Tích hợp nhãn nhận diện trên Terminal HUD và tập dữ liệu phân tích.

2. **Sổ Nhật Ký Tín Hiệu Online & Google Sheets Sync:**
   - Tự động ghi chép và theo dõi toàn diện vòng đời tín hiệu (P&L, MFE, MAE, trạng thái $T+2.5$, Take Profit, Trailing Stop).
   - Tự động đồng bộ hai chiều lên Google Sheets qua Apps Script Webhook siêu nhẹ, kết nối trực tiếp với Google Looker Studio để trực quan hóa hiệu suất hoàn toàn miễn phí.

3. **Xuất Bản Tự Động Tập Dữ Liệu ML `data/ml_signals_dataset.csv`:**
   - Lưu trữ Vector đặc trưng $T_0$ bất biến cùng biến mục tiêu $y$ (`outcome_label`, `target_win_binary`) phục vụ huấn luyện các mô hình Machine Learning / Deep Learning trên Google Colab.

---

### Tier 15: Đồng Bộ Hóa Toàn Diện Dashboard & Live Ticker 30 Giây (ADR-012)

1. **Xóa Bỏ Hardcode & Tính Toán Động 4 Thẻ Chỉ Số Header:**
   - **Khối Ngoại Ròng: Rổ Top vs. Toàn Sàn (Dual Foreign Flow & Divergence):** Định danh tường minh `Khối Ngoại Ròng: Rổ Top vs. Toàn Sàn`, hiển thị song hành số liệu mua ròng Rổ Top ($\text{Net}_{\text{Top}}$) và Toàn sàn VN-Index ($\text{Net}_{\text{Market}}$), chuẩn hóa độ lệch $\Delta \text{Flow} = \text{Net}_{\text{Top}} - \text{Net}_{\text{Market}}$ và phân loại tự động 4 trạng thái thị trường (`SIÊU SÓNG ĐỒNG THUẬN`, `ĐÃI CÁT TÌM VÀNG`, `KÉO TRỤ PHÂN HÓA`, `ÁP LỰC XẢ DIỆN RỘNG`).
   - **Độ Rộng Danh Mục (Momentum Breadth):** Tính tỷ lệ cổ phiếu giữ xung lực dẫn dắt (RS/Composite $\ge 70$).
   - **Ngành Dẫn Dắt (Leading Sector):** Gom nhóm ngành tự động dựa trên tọa độ RRG thực tế và số lượng ứng viên dẫn đầu.
   - **Gán ID Semantic:** Cung cấp ID cho tất cả thẻ chỉ số để JavaScript cập nhật thời gian thực.

2. **Vòng Lặp Polling 30 Giây Phía Trình Duyệt (Real-Time Live Ticker):**
   - Lặp lại `fetchLivePrices()` định kỳ mỗi 30 giây (`setInterval(fetchLivePrices, 30000)`), liên tục kéo giá từ VPS Datafeed.
   - Đồng bộ cột giá khớp kèm `% Biến động` đổi màu chuẩn Sở Giao dịch.
   - Tự động đánh giá lại Vùng Mua và Cắt Lỗ thời gian thực: Cảnh báo `MUA ĐUỔI ⚠️` nếu giá vượt quá $3\%$ điểm bùng nổ, `CHẠM SL 🔴` khi thủng stop loss, `ĐẠT TP1 🎯` khi chạm chốt lời 1.
   - Cập nhật nhãn thời gian phân định rõ ràng giữa chu kỳ quét AI toàn diện và dòng giá khớp lệnh trực tuyến.

---

### Tier 16: Quy Trình Rà Soát Dashboard Đa Tầng & Audit Logic Từng Cột Dữ Liệu (ADR-013 & multi-layer-dashboard-audit)

1. **Bộ Kỹ Năng Độc Quyền `multi-layer-dashboard-audit`:**
   - Ban hành quy chuẩn bắt buộc cho mọi hoạt động audit, rà soát hoặc tối ưu hóa giao diện Dashboard và báo cáo tài chính.
   - Ngăn chặn triệt để hiện tượng "Hút tầm nhìn" (Tunnel Vision) chỉ sửa các lỗi hiển thị bề nổi (như hardcode thẻ Header, timer JS, CSS layout) mà bỏ qua logic nghiệp vụ của các cột trong bảng dữ liệu.

2. **Khung Audit 3 Tầng Độc Lập:**
   - **Tầng 1 (Presentation & Stream):** Không hardcode, hỗ trợ Live Ticker 30s, đúng chuẩn bảng màu sàn giao dịch, giao diện vừa vặn 100% màn hình.
   - **Tầng 2 (Data Pipeline & Continuity):** Session Debounce 30 phút, Test Pollution Guard, Rolling Window bảo tồn bộ nhớ.
   - **Tầng 3 (Column-by-Column Domain Logic):** Audit từng cột từ trái qua phải, cơ chế fallback lịch sử đa phiên cho cột biến động `Kỳ Trước`, kiểm tra tính nhất quán của dấu và nhãn dán.

3. **Thử Nghiệm Investor Persona Test:**
   - Đảm bảo toàn bộ bảng số liệu phản ánh trực quan, trung thực và hỗ trợ ra quyết định đầu tư thực tế trong chu kỳ T+2.5.

---

### Tier 17: Khử Nghẽn Bộ Lập Lịch GitHub Scheduler & Phòng Vệ Client Live Stream (ADR-015)

1. **Khử Nghẽn Hàng Đợi Cron (Scheduler Decollision):**
   - Phân tán các mốc cron sang phút lệch (`:18`, `:48`, `:08`, `:35`) nhằm triệt tiêu hiện tượng nghẽn hàng đợi (queue starvation) của bộ điều phối GitHub Actions Scheduler trong các khung giờ cao điểm toàn cầu.
   - Bổ sung `exports/index.html` và `exports/404.html` vào quy trình commit tự động của GitHub Actions trên nhánh `main`.

2. **Phòng Vệ Định Dạng Dữ Liệu Client (WAF HTML Response Guard):**
   - Kiểm tra định dạng phản hồi từ API bảng giá trước khi gọi `JSON.parse()`, bảo vệ client JS không bị ném ngoại lệ khi máy chủ dữ liệu bên thứ ba trả về mã HTML lỗi (WAF / Rate limit), giữ kết nối `🟢 Live VPS` luôn ổn định.

---

### Tier 18: Tích Hợp External Cron Webhook Dispatch & Cloudflare Worker (ADR-016)

1. **Khắc Phục Triệt Để Drop/Delay Queue của GitHub Actions Native Scheduler:**
   - Mở rộng workflow `.github/workflows/scanner_and_pages.yml` hỗ trợ sự kiện `repository_dispatch` (types: `[external_scan, fialda_scan]`).
   - Cung cấp module CLI chuẩn `scripts/trigger_scan.py` sử dụng thư viện `urllib.request` không phụ thuộc thư viện ngoài, hỗ trợ dispatch từ mọi môi trường qua `repository_dispatch` hoặc `workflow_dispatch`.

2. **Hạ Tầng Kích Hoạt Không Trễ (Zero-Delay Triggers):**
   - Tích hợp Cloudflare Worker script `scripts/cloudflare_worker_cron.js` tận dụng Cron Triggers serverless chạy miễn phí 100%, độ trễ 0 giây.
   - Tài liệu hóa quy trình cấu hình webhook 0-code trên `cron-job.org` (`docs/guides/EXTERNAL_CRON_SETUP.md`) với Fine-Grained GitHub PAT đảm bảo bảo mật và kích hoạt quét đúng từng giây trong giờ giao dịch.

---

### Tier 19 [ACCEPTED — ADR-017]: Hệ Thống Bảo Vệ Nhà Đầu Tư Nhỏ Lẻ T+2.5, Chống Mua Đuổi & Khóa Sàn Trung Thực

> **Trạng thái hiện tại:** `ACCEPTED & IMPLEMENTED (100% — 117/117 TESTS PASSING)` (Xem báo cáo nghiệm thu Trước/Sau đầy đủ tại [`docs/plans/RETAIL_T25_BLINDSPOT_REMEDIATION_PLAN.md`](plans/RETAIL_T25_BLINDSPOT_REMEDIATION_PLAN.md) và [`ADR-017`](decisions/ADR-017-retail-t25-anti-chasing-and-risk-remediation-plan.md)).

1. **Giai đoạn 1 (Data Integrity & Anti-Climax Gate):** Xóa bỏ hoàn toàn công thức ước lượng dòng tiền nội giả định `abs(foreign_net) * 1.5` trong `classify_dual_flow`, mở khóa cảnh báo `🔴 NGUY HIỂM XẢ` (`RUI_RO_XA`); tính `ADTV20` trung bình 20 phiên thực tế từ OHLCV Entrade (loại 100% mã `< 15.0 tỷ`); kết nối `compute_volume_profile` (`POC/VAL/VAH`) và `ATR(14)` thật để loại các mã phân phối nặng `Acc/Diss = E` và khóa mua đuổi khi giá vượt `POC > 2.5 * ATR(14)`, kèm cảnh báo bẫy kéo sớm phiên sáng `09:15–11:15`.
2. **Giai đoạn 2 (T+2.5 Structural SL & Market Breadth Circuit Breaker):** Bổ sung `calculate_t25_structural_stop_loss` mở biên chịu nhiễu đóng băng $\sqrt{2.5} \times \text{ATR}_{14}$ và nền `VAL` trong dải `[-4.5%, -7.5%]`, cộng bù `0.40%` phí/thuế hai chiều vào `TP1/TP2`; triển khai `src/sector_engine/market_breadth.py` và kéo giá thực `VN30F1M / VN30` để tự động bật cầu chì đỏ `⛔ CẦU CHÌ T+2.5: TẠM NGỪNG MUA MỚI` khi độ rộng thị trường `< 35%` hoặc `Basis <= -8.0`.
3. **Giai đoạn 3 (Unified Anti-FOMO Anchor & Retail Cold-Start Sizing):** Hợp nhất `active_signals.jsonl` trực tiếp lên bảng Top 20 (`latest_scan.md` & `exports/index.html`): khóa cứng vùng mua vào `entry_original` ngày `T0`, loại 100% mã vừa gãy `STOPPED_OUT` (cooldown 3 phiên), khóa `BULL_TRAP_REJECT` theo `MFE > +5%` và tách nhãn `STALE_SIGNAL` (`🟠 QUÁ HẠN T+3`); bổ sung `calculate_retail_t25_position_size` giới hạn `<= 20% NAV`/mã (`0% Margin`) khi `0%` đệm `T+0` và cảnh báo lô chẵn `100 cp` HOSE đối với cổ phiếu mệnh giá cao.
4. **Giai đoạn 4 (Honest Floor-Lock Backtest & Tab 2 Walk-Forward):** Chặn khớp bán khi đóng cửa nằm sàn trắng bên mua (`price <= band.floor_price + 1e-4`), khớp cắt lỗ theo `min(bar.open, stop_loss_price)` cho phiên nhảy Gap-Down trong `T25BacktestEngine`, đồng bộ `WalkForwardCoordinator` và hiển thị minh bạch số lần khóa sàn / kẹt `T+2.5` trên Tab 2 của Web Terminal.
5. **Giai đoạn 5 (3-Layer Column-by-Column Audit & Before/After Acceptance):** Hoàn tất kiểm định 3 tầng trên toàn bộ 15 cột dữ liệu `#top-stocks-table` và cập nhật 100% Ma trận Đối chiếu Nghiệm thu Trước & Sau.

---

### Tier 20 [ACCEPTED — ADR-018]: Đại Tu Tầng API & Data Crawling — Connection Pooling, Tự Doanh Thực Chứng, BCTC Đa Ngành & Chuẩn Hóa Đơn Vị VPS

> **Trạng thái hiện tại:** `ACCEPTED & IMPLEMENTED (100% — 128/128 TESTS PASSING)` (Xem chi tiết tại [`ADR-018`](decisions/ADR-018-api-crawling-resilience-and-schema-alignment.md)).

1. **HTTP Session Pooling, Retry & Batch `GetExpertAZ`:** Chuyển toàn bộ kết nối HTTP trong `FialdaScanner` và `VNMarketClient` sang `requests.Session` tái sử dụng kết nối TCP/TLS Keep-Alive kèm `HTTPAdapter` & `Retry`; nạp hàng loạt >310 mã qua `/api/services/app/Expert/GetExpertAZ` chỉ trong 1 request (`~0.1s`), triệt tiêu hoàn toàn lỗi nghẽn TLS Handshake làm sai lệch điểm RS/IBD về `50/'C'`.
2. **Dòng Tiền Tự Doanh Thực Tế (`Market/GetTuDoanhV2`) & BCTC Đa Ngành:** Thay thế trường ảo `PropTrade` bằng dữ liệu thật từ `/api/services/app/Market/GetTuDoanhV2` (toàn sàn & từng cổ phiếu); phân luồng tự động BCTC KQKD theo đúng chuẩn kế toán Ngân hàng (`GetFS_IncomeStatement_Bank`: `isB38` TOI, `isB40` PPOP), Chứng khoán (`_Security`), Bảo hiểm (`_Insurance`) và Sản xuất (`_General`), khắc phục triệt để lỗi `0.0 tỷ` doanh thu ngân hàng; đồng bộ live `P/B` và `P/E` cho bảng CAMEL từ `BasicInfo`.
3. **Chặn Sự Kiện Cổ Tức Giả Khi Online & Failover Đa Nguồn OHLCV/Giá:** Khi kết nối API thật (`HTTP 200`), nếu `GetUpcomingEvents` rỗng sẽ tự động fallback sang `GetRecentEvents` và trả về `[]` trung thực nếu không có sự kiện, tuyệt đối không chèn lịch cổ tức giả `2026-11-15`; chuẩn hóa trường `DailyStatistic.avgVol20D`, khóa số ít `"noChange"` trong `parse_market_breadth_dict`, bỏ request lỗi `HTTP 400` (`/ohlcs/stock?symbol=VN30F1M`), và liên thông dự phòng `Entrade <-> Fialda TradingView/GetOHLC <-> VPS Datafeed`.
4. **Chuẩn Hóa Đơn Vị Live VPS (`1e6`) & Phòng Vệ Webhook Google Sheets:** Sửa phép chia giá trị mua/bán Khối ngoại từ VPS (`fBValue`/`fSValue` đơn vị `1,000 VND`) từ `/ 1e9` sang `/ 1e6` kèm `{ cache: 'no-store' }` và đồng bộ từng ô `.live-foreign` trên bảng Top 20; chặn false-positive khi Google Apps Script chuyển hướng về trang HTML đăng nhập `accounts.google.com`.





### Tier 21 [ACCEPTED - ADR-019]: Cổng Mua Mới Chặt Chẽ & Sổ Cái Tín Hiệu ML v2

> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-019`](decisions/ADR-019-airtight-new-buy-gates-and-ml-signal-ledger-v2.md), test: `tests/test_new_buy_gates_and_ml_ledger.py`).

1. **Điều kiện được MUA MỚI:** không gãy nền (`-2.0 <= ATR-dist-POC <= +2.5`, từ ADR-035: `<= +3.0`; giá `>= VAL - 1.2 ATR`), EPS TTM >= 0, Ngân hàng không CAMEL < 50 (trừ chân sóng A/B), exposure `SAFE/MODERATE`, sau T0 giá trong `-1.5% .. +3.0%` và `< 3` phiên giao dịch thực.
2. **Thăm dò <= 30% (`BUY_CAUTION`):** `+3% .. +5%`, `-2.5% .. -1.5%`, hoặc exposure `HIGH`.
3. **CẤM MUA MỚI:** `> +5%`, Bull-Trap (MFE > 5% rồi xìu), `< -2.5%` dưới T0, quá `3` phiên thực, `CRITICAL`, Cầu chì vĩ mô, hoặc đã `STOPPED_OUT` trong 3 phiên thực.
4. **Bất biến vùng giá:** `SL < Entry_Low <= Entry_High < TP1 < TP2`.
5. **Sổ cái ML v2:** `signal_id`, `schema_version`, `trading_days`, khóa trạng thái đóng, archive `data/signal_history_ml.jsonl`, làm mới giá live cho mã rớt Top 20, `is_ml_ready`.

---

### Tier 22 [ACCEPTED - ADR-020]: Tab 2 Sổ Cái Vị Thế Khuyến Nghị & Theo Dõi Lãi/Lỗ PnL (T+ Tracker) — Cơ Chế Rời Bảng Khi Đạt TP2 & Đồng Bộ Live PnL VPS

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% — 138/138 TESTS PASSING)` (xem [`ADR-020`](decisions/ADR-020-tab2-active-positions-tracker-and-tp-lifecycle.md), test: `tests/test_positions_tracker_tab.py`).

1. **Thay Thế Tab 2 Walk-Forward & Sắp Xếp Theo Ngày Mua T0:** Chuyển đổi Tab 2 từ báo cáo kiểm định lịch sử sang bảng thực chiến **"SỔ CÁI VỊ THẾ KHUYẾN NGHỊ ĐANG NẮM GIỮ & THEO DÕI LÃI/LỖ PnL (T+ TRACKER)"** (`#active-positions-table`). Bảng được sắp xếp mặc định theo ngày mua gần nhất (`first_signal_date` descending — mã mới mua $T_0$ hiển thị trên đầu để nhà đầu tư theo dõi sát chu kỳ hàng về), thứ cấp theo % PnL giảm dần.
2. **Quy Tắc Rời Bảng Khi Hoàn Thành Mục Tiêu TP2:** Các vị thế đã đạt mục tiêu chốt lời toàn phần (`status == "TP2_REACHED"`, như HDC +12.5%) hoặc đã đóng bảo toàn vốn (`STOPPED_OUT`) đã kết thúc sứ mệnh và tự động biến mất khỏi bảng chính đang chạy, được gom vào ngăn collapsible lưu trữ lịch sử để giữ bảng luôn tinh gọn.
3. **Phân Loại & Quyết Nghị Thực Chiến:**
   - Mã đã đạt TP1 và đang gồng lãi 50% còn lại tới TP2 (như TCH +5.5% / +7.1% tím trần, trailing stop hòa vốn 11.90) hiển thị nổi bật với huy hiệu `🎯 ĐÃ CHỐT 50% TP1 — GỒNG LÃI TỚI TP2 (CẤM MUA ĐUỔI)`.
   - Cảnh báo triệt để tâm lý FOMO mua đuổi: nhà đầu tư mở Tab 2 thấy mã đã bùng nổ từ trước và đang gồng lãi thì tuyệt đối không mua đuổi.
4. **Đồng Bộ Live PnL VPS Thời Gian Thực:** Client-side JS tự động nạp giá live từ VPS qua `.live-price[data-sym]` và tính toán lại `.live-pnl[data-sym]` (`data-entry`) mỗi 30 giây, tự động đổi màu theo thị giá (tím trần, xanh sàn, xanh lãi, đỏ lỗ) và chuyển đổi huy hiệu khuyến nghị (`.pos-badge`).
5. **Tối Ưu Hiệu Năng Terminal:** Loại bỏ việc chạy lại toàn bộ Walk-Forward Coordinator nặng khi sinh HTML, giảm thời gian render Terminal xuống ~0.5 giây.

---

### Tier 23 [ACCEPTED - ADR-021]: Tìm Kiếm Định Lượng & Đánh Giá Cổ Phiếu Tức Thì (Quant Quick-Check Search) — Pre-Computed Snapshot Client-Side JS

> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-021`](decisions/ADR-021-quant-quick-check-search-instant-evaluation.md), test: `tests/test_quant_quick_check_search.py`).

1. **Kiến Trúc Pre-Computed Snapshot Search:**
   - Khi `generate_terminal_html()` thực thi, hệ thống tự động tổng hợp bộ dữ liệu `QUANT_SEARCH_SNAPSHOT` nhúng trực tiếp vào mã nguồn HTML.
   - Cung cấp khả năng tìm kiếm tức thì cho >310 mã cổ phiếu trên thị trường trực tiếp trên RAM trình duyệt (`< 1ms`), triệt tiêu 100% rủi ro nghẽn mạng hoặc dính rate-limit do tuyệt đối không dùng Dynamic Server-side Search.
2. **Đánh Giá Cổng Mua Tier 21 Tức Thì:**
   - Phân loại rõ ràng 5 trạng thái hành động thực chiến: `VÙNG MUA CHUẨN 🟢`, `THĂM DÒ <=30% 🟡`, `CẤM MUA ĐUỔI ⛔`, `SUY YẾU/CHỜ TẠO ĐÁY 🛑`, hoặc `CẦU CHÌ VĨ MÔ 🛑`.
3. **Bộ Chỉ Số Quantamental Cốt Lõi:**
   - Hiển thị đầy đủ: Sức mạnh giá RS 1M (1-99), Piotroski F-Score (0-9), William O'Neil IBD Composite Rating (1-99), Hạng tích lũy Order Flow (A-E), Động lượng RRG (Leading/Weakening/Lagging/Improving), và Dòng tiền Cá mập Dual Flow (Khối ngoại & Tự doanh).
4. **Thống Kê Quá Khứ (Bot Track Record):**
   - Tự động trích xuất lịch sử khuyến nghị từ `data/active_signals.jsonl`, `data/signal_history_ml.jsonl`, và `data/ml_signals_dataset.csv`.
   - Báo cáo số lần khuyến nghị, tỷ lệ Thắng/Thua (Wins/Losses), Win Rate %, và Lợi nhuận trung bình % (% Avg PnL).
5. **Cảnh Báo Hàng Rác & An Toàn Vốn (Anti-Junk Guard):**
   - Tự động cảnh báo đỏ đối với các cổ phiếu thanh khoản yếu (ADTV20 < 15 tỷ; từ ADR-035 = ngưỡng MUA của policy đang chạy, mặc định 10 tỷ) hoặc F-Score thấp (< 4/9), giải thích rõ nguy cơ kẹp vốn để bảo vệ an toàn cho nhà đầu tư cá nhân.

---

### Tier 24 [ACCEPTED - ADR-022]: Khung Chuẩn Hóa Tiền Xử Lý Dữ Liệu ML & Bộ Đánh Giá Toàn Diện Hệ Thống (System & ML Evaluator)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-022`](decisions/ADR-022-ml-preprocessing-pipeline-and-system-evaluator.md), test: `tests/test_ml_preprocessor_and_eval.py`).

1. **Khung Tiền Xử Lý Dữ Liệu ML Siêu Nhẹ (`src/ml/preprocessor.py`):**
   - Lớp `MLSignalPreprocessor` thuần NumPy/Pandas (< 15KB) đảm bảo Zero-Waste Mandate (< 15MB).
   - `clean_and_filter_schema(drop_legacy=True)`: Phân lập và loại bỏ 78 mẫu cũ `v1_legacy` bị khuyết đặc trưng T0 khi huấn luyện mô hình chất lượng cao.
   - `winsorize_dataframe()`: Khử nhiễu ngoại lai tài chính theo phân vị 1% – 99% cho PE, PB, ADTV, thanh khoản, trượt giá.
   - `robust_scale_dataframe()`: Chuẩn hóa theo Trung vị (Median) và IQR, chống biến dạng do biên độ trần/sàn.
   - `calculate_class_weights()`: Tính trọng số mẫu $w_j = \frac{N}{K \cdot n_j}$ giải quyết triệt để mất cân bằng nhãn 95:5.
   - `purged_train_test_split()`: Phân chia tập dữ liệu chuỗi thời gian có đệm thanh toán T+2.5 (3 phiên) ngăn chặn hoàn toàn rò rỉ dữ liệu (Lookahead Leakage).
2. **Khung Kiểm Toán & Đo Lường Sẵn Sàng ML (`src/ml/dataset_validator.py`):**
   - Lớp `MLDatasetValidator` tự động đo lường: Quy mô mẫu thực tế vs Ngưỡng chuẩn thống kê ($\ge 500$ mẫu), Tỷ lệ mẫu v2 chuẩn hóa, Độ hoàn thiện đặc trưng V2, Tỷ lệ mất cân bằng nhãn nhị phân.
   - Phát cảnh báo định lượng khi dữ liệu chưa đủ điều kiện để ngăn chặn huấn luyện mô hình sai lệch.
3. **Script Đánh Giá Toàn Diện 1-Click (`scripts/evaluate_system_and_ml.py`):**
   - Thực thi đồng thời 3 tầng kiểm toán: Walk-Forward Backtesting (2021 – 2026), Sổ cái tín hiệu thực tế (Live Track Record), và Thẩm định chất lượng dữ liệu ML.
   - Tự động xuất bản báo cáo phân tích toàn diện tại `reports/system_and_ml_evaluation.md`.

---

### Tier 25 [ACCEPTED - ADR-023]: Cơ Chế Duy Trì Vị Thế Khuyến Nghị Trong Ngày (Same-Day Intraday Signal Retention Policy) & Chuyển Giao Tab 2 Khi Qua Ngày (T+1)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-023`](decisions/ADR-023-intraday-signal-retention-policy.md), test: `tests/test_intraday_signal_retention.py`).

1. **Quy Tắc Duy Trì Trong Ngày (Same-Day Retention on Tab 1):**
   - Mọi mã cổ phiếu đã phát sinh tín hiệu khuyến nghị mua trong ngày hôm nay ($T_0$, `first_signal_date` cùng ngày với ngày quét hiện tại) và **vẫn còn hiệu lực** (`is_closed == False`, `status != "STOPPED_OUT"`) **bắt buộc phải được giữ lại (retained / pinned)** trên Bảng Khuyến Nghị Tab 1 trong suốt phiên giao dịch, bất kể biến động thứ hạng `ranking_score` tức thời của các chu kỳ quét buổi chiều.
   - Triệt tiêu 100% hiện tượng mã vừa khuyến nghị sáng nay bị rơi khỏi Top 20 buổi chiều khiến nhà đầu tư băn khoăn.
2. **Cập Nhật Trạng Thái & Chống FOMO Mua Đuổi:**
   - Nếu thị giá còn trong biên độ an toàn $\le +1.5\%$ so với giá vào $T_0$: Giữ nhãn `🟢 VÙNG MUA CHUẨN`.
   - Nếu thị giá đã tăng mạnh $> +1.5\%$ (như `VCK` tăng từ 28.10 lên 28.60, tức +1.8%): Khóa quyền mua đuổi và hiển thị huy hiệu đỏ cảnh báo `⛔ ĐÃ CHẠY > 1.5% — CẤM MUA ĐUỔI (T0)`.
3. **Quy Tắc Chuyển Giao Khi Qua Ngày ($T+1$):**
   - Khi bước sang ngày tiếp theo (`now_vn.date() > first_signal_date.date()`, tức $T \ge 1$), mã đã hoàn thành vai trò phát tín hiệu mở mới của ngày $T_0$.
   - Hệ thống tự động loại bỏ việc ghim trên Tab 1 để nhường chỗ cho các cơ hội mới của ngày tiếp theo.
   - Toàn bộ quyền theo dõi được chuyển giao sang **Tab 2: Sổ Cái Vị Thế Đang Nắm Giữ & Theo Dõi Lãi/Lỗ PnL (T+ Tracker)** theo chu kỳ từ $T+1$ đến $T+20$ cho tới khi chốt lời TP2 hoặc cắt lỗ.
4. **Ngoại Lệ Vi Phạm Cắt Lỗ:** Nếu mã bị Stop Loss trong ngày (`STOPPED_OUT`), tín hiệu bị coi là hết hiệu lực, ngay lập tức rời Tab 1 và chuyển vào ngăn lưu trữ đóng vị thế của Tab 2.

---

### Tier 27 [ACCEPTED - ADR-026]: Kiểm Định Lịch Sử Thực Chiến 3 Năm (2024 - 2026) Không Nhìn Trước Dữ Liệu (In-Memory Multi-Year Backtesting Engine with Zero Look-Ahead & Zero-Waste)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% PASSING)` (xem [`ADR-026`](decisions/ADR-026-real-historical-backtesting-2024-2026-zero-lookahead.md), test: `tests/test_backtest_2024_2026_zero_lookahead.py`).

1. **Nạp Dữ Liệu Lịch Sử Thật Trực Tiếp Trên RAM (In-Memory Zero-Waste):**
   - Kéo trực tiếp chuỗi nến ngày (`1D`) từ API công khai DNSE Entrade cho `VNINDEX` và rổ 30–40 cổ phiếu thanh khoản lớn từ `01/10/2023` đến `08/11/2026` (772 phiên).
   - Q4/2023 (65 phiên) đóng vai trò Warm-Up Buffer để tính sẵn MA20, ATR14, ADTV20, Volume Profile trước ngày `02/01/2024`.
   - Xử lý 100% trên RAM, 0 byte dữ liệu lưu ra ổ cứng (bảo toàn Zero-Waste `< 15MB`).
2. **5 Chốt Chặn Toán Học Chống Look-Ahead (Zero Look-Ahead Invariants):**
   - **Khớp lệnh trễ Next-Bar Open:** Tín hiệu đóng phiên $t$ (`bar.close`) chỉ khớp tại giá mở cửa phiên $t+1$ (`bar.open`). Hủy lệnh nếu nhảy Gap $> 2.5 \times \text{ATR}_{14}$ hoặc kịch trần.
   - **Strict Causal Truncation Proof:** Mọi chỉ báo tại ngày $t$ chỉ dùng dữ liệu $\le t$, kiểm chứng bằng bài test cắt cụt dữ liệu tại $t_{\text{mid}}$ đối chiếu trùng khớp 100% NAV và Trade Records.
   - **Point-in-Time BCTC:** Báo cáo tài chính Quý $Q$ chỉ được mở khóa sau ngày nộp chính thức (`filing_date`: Q1 ngày 28/04, Q2 ngày 30/07, Q3 ngày 30/10, Q4 ngày 30/01 năm sau).
   - **Ràng buộc T+2.5 & Khóa Sàn:** Mua tại $T_0$ chỉ bán được từ chiều $T+2$; nếu đóng cửa nằm sàn (`bar.close <= floor_price`), lệnh bán bị khóa kẹt.
   - **Bộ Quy Tắc ADR-024:** Khớp cắt lỗ theo đáy thật `bar.low`, nâng Stop Loss hòa vốn tại TP1 (`1.5R`), và tất toán xoay vòng vốn `Time-Stop T+7` nếu lãi $< +3.0\%$.
3. **Phân rã Kết quả Từng Năm & CLI Trực tiếp:**
   - Cung cấp phương thức `coord.run_multi_year_2024_2026()` bóc tách hiệu suất từng năm `2024`, `2025`, `2026` và tổng kỳ 3 năm.
   - CLI: `python -m src.backtesting.walk_forward --real-data`.

---

### Tier 28 [ACCEPTED - ADR-027]: Tự Động Lưu Trữ Vòng Đời Tín Hiệu Đã Đóng & Chuẩn Hóa Logic Hiển Thị Bảng Lịch Sử Vị Thế

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% PASSING)` (xem [`ADR-027`](decisions/ADR-027-signal-lifecycle-auto-archive-and-closed-positions-domain-audit.md), test: `tests/test_positions_tracker_tab.py`).

1. **Tự Động Thu Gom & Lưu Trữ Vòng Đời (Lifecycle Pruning & Archival):**
   - Vị thế có `is_closed == True` sau khi hết thời gian lưu sổ cái (>3 phiên giao dịch thực tế) tự động được chuyển sang `data/signal_history_ml.jsonl` và xóa khỏi `data/active_signals.jsonl`.
   - Giúp sổ cái ngầm luôn tinh gọn, bảo toàn dung lượng Zero-Waste `< 15MB` và loại bỏ 100% dữ liệu thử nghiệm cũ gây hiểu lầm.
2. **Minh Bạch Dòng Thời Gian Khuyến Nghị (Timeline Transparency):**
   - Bổ sung 2 cột thời gian `Ngày Vào T0` và `Ngày Đóng` vào bảng Lịch sử vị thế hoàn thành toàn vòng trên Dashboard.
3. **Bất Biến Miền Cắt Lỗ (Stopped-Out Domain Invariant):**
   - Với mọi vị thế vi phạm cắt lỗ (`STOPPED_OUT`), giá đóng hiển thị bắt buộc là giá kích hoạt Stop Loss thực tế `min(current_price, stop_loss)` và PnL luôn mang dấu âm/hòa vốn, triệt tiêu hoàn toàn lỗi hiển thị PnL dương xanh cạnh nhãn Cắt Lỗ.

---

### Tier 29 [ACCEPTED - ADR-028]: Tab Vị Thế Đã Khuyến Nghị (TP/SL), Hiển Thị Chỉ Số Đánh Giá Tại T0 & Bộ Máy Tự Học Hậu Kiểm (T0 SL vs TP Attribution)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% PASSING)` (xem [`ADR-028`](decisions/ADR-028-t0-metrics-audit-tab-and-sl-post-mortem-attribution.md), test: `tests/test_positions_tracker_tab.py`).

1. **Hiển Thị Bộ Chỉ Số Đánh Giá Tại Thời Điểm Khuyến Nghị ($T_0$ Snapshot):**
   - Bổ sung cột `Chỉ Số Đánh Giá Tại T0` trực tiếp vào cả bảng Vị thế đang nắm giữ (`#active-positions-table`) và bảng Lịch sử vị thế đã đóng (`#closed-positions-table`, mặc định mở sẵn) trên Tab 2.
   - Bổ sung dữ liệu 14 chỉ số đánh giá gốc tại thời điểm mua $T_0$ (`Điểm AI`, `IBD Composite`, `RS 1M`, `Tích lũy A-E`, `RRG Ratio/Mom`, `Khối ngoại & Tự doanh T0`, `ADTV20 & Điểm thanh khoản`, `POC T0 & Độ lệch ATR`, `Độ rộng TT & Basis VN30F1M`).
2. **Bộ Máy Tự Học & Tái Đánh Giá Chỉ Số T0 Trên Các Lệnh Bị SL (`evaluate_t0_signal_quality_and_diagnosis`, `analyze_t0_sl_vs_tp_attribution`):**
   - Tự động bóc tách điểm mạnh và điểm yếu tại $T_0$ cho từng vị thế.
   - Đối chiếu thống kê trung bình chỉ số $T_0$ giữa tập lệnh Chốt lời (`TP`) và tập lệnh Cắt lỗ (`SL`), tính điểm tầm quan trọng (`importance_score` thang 100) và đề xuất quy tắc lọc tự động nhằm loại bỏ các thiết lập có xác suất SL cao trong tương lai.

---

### Tier 30 [ACCEPTED - ADR-029]: Hợp Nhất Sổ Cái Vị Thế & Đối Soát Chỉ Số T0 Thành Một Bảng Tổng Hợp Duy Nhất (Hybrid Unified Cockpit)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% PASSING)` (xem [`ADR-029`](decisions/ADR-029-unified-positions-and-t0-audit-cockpit.md), test: `tests/test_positions_tracker_tab.py`).

1. **Hợp Nhất Toàn Bộ Vòng Đời Vị Thế Vào 1 Bảng Duy Nhất (Anti-Data-Overload Unified Table):**
   - Tích hợp toàn diện Tab 2 (Sổ cái vị thế đang mở và lịch sử đã đóng) cùng Tab 3 (Đối soát T0) thành một bảng tổng hợp duy nhất: `TAB 2: SỔ CÁI & ĐỐI SOÁT VỊ THẾ TOÀN VÒNG (T+ TRACKER • T0 → TP/SL)`.
   - Cấu trúc bảng 8 cột tinh gọn với kỹ thuật ô dữ liệu đa tầng (multi-tiered stacked cells): `Mã CP / Ngành & Khối Lượng Mua`, `Trạng Thái & Vòng Đời`, `Giá Mua T0 & Giá Hiện Tại / Đóng`, `Lãi / Lỗ PnL & Tiến Độ TP/SL`, `Thời Gian & Chu Kỳ Nắm Giữ (T+)`, `Chỉ Số Đánh Giá Tại T0 ($T_0$ Quant Snapshot)`, `Hành Động Khuyến Nghị Tiếp Theo`, `Lý Do Đóng & Chẩn Đoán AI`.
   - Triệt tiêu 100% hiện tượng phân mảnh dữ liệu, cuộn ngang quá mức hay trùng lặp thông tin giữa các tab.
2. **Thanh 5 Bộ Lọc Tức Thì (Instant Category Filter Bar):**
   - Cung cấp 5 nút lọc nhanh Client-Side JS (`Tất Cả`, `🟢 Đang Nắm Giữ`, `🎯 Đã Chốt Lời TP`, `🛑 Đã Cắt Lỗ SL`, `⏱️ Tất Toán T+7`), phản hồi `< 1ms` không giật lag.
3. **Tích Hợp Bảng AI Hậu Kiểm Phân Tích SL vs TP Tự Học Vào Khung Collapsible:**
   - Đặt bảng phân tích AI Hậu kiểm (`#t0-attribution-table`) trong khung `<details id="hud-tab-t0-audit" open>`, cho phép nhà đầu tư xem ngay tương quan chỉ số T0 giữa lệnh Thắng và Lệnh Thua hoặc thu gọn khi cần tập trung theo dõi bảng sổ cái.
4. **Bảo Toàn Khả Năng Live Streaming & Tương Thích Ngược 100%:**
   - Giữ nguyên các định danh CSS (`.live-price`, `.live-pnl`, `.pos-badge`) để bộ kéo giá VPS live cập nhật mượt mà.
   - Tương thích hoàn toàn với các phím tắt và hàm điều hướng cũ (`switchHudTab('t0-audit')` hay `'t0_audit'` tự động chuyển mượt vào bảng hợp nhất).

---

### Tier 32 [ACCEPTED - ADR-031]: Cố Định Khung Cột Freeze Panes, Bảng Đơn Sắc Monochromatic & Tách Bạch 19 Cột Chỉ Số Riêng Biệt (Tab 2)

> **Trạng thái:** `ACCEPTED & IMPLEMENTED (100% PASSING)` (xem [`ADR-031`](decisions/ADR-031-tab2-freeze-panes-and-monochromatic-indicator-decomposition.md), test: `tests/test_positions_tracker_tab.py`).

1. **Cố Định Khung Cột 2 Chiều Đến Hết Cột Chốt Lời TP (Dual-Axis Freeze Panes Grid - 9 Sticky Columns):**
   - **Cố định hàng tiêu đề (Vertical Sticky Header):** Khung `.table-container-sticky` có `max-height: 72vh; overflow: auto;`. Toàn bộ thẻ `th` được cố định (`position: sticky; top: 0; z-index: 20; background: #0b111e;`), giữ nguyên tiêu đề cột khi cuộn dọc theo dõi danh sách dài.
   - **Cố định toàn bộ 9 cột từ STT đến Chốt Lời TP (Horizontal Sticky Columns 1 - 9):** Cố định liên tục các cột `STT` (left: 0), `Mã CP` (left: 44px), `Trạng Thái` (left: 140px), `Chu Kỳ (Ngày Vào T0 • Ngày Đóng)` (left: 250px), `Giá Vốn` (left: 385px), `Giá Thoát/Live` (left: 460px), `Lãi/Lỗ PnL %` (left: 545px), `Cắt Lỗ SL` (left: 640px) và `Chốt Lời TP` (left: 725px) kèm đường viền ngăn cách `2px solid #334155` và đổ bóng `box-shadow` nổi bật (`z-index: 15`). Khi nhà đầu tư cuộn ngang kiểm tra các chỉ số kỹ thuật/dòng tiền sâu ở phía sau (AI, IBD, RS, RRG, Ngoại, Tự Doanh, POC, Thanh Khoản, Chẩn đoán), toàn bộ phân vùng thông tin vị thế cốt lõi luôn được neo cố định không bị che khuất.
   - **Giao thoa góc trên trái (Top-Left Corners):** Chín ô tiêu đề góc từ STT đến TP được cấp `z-index: 35`, đảm bảo hiển thị trên cùng khi cuộn đồng thời cả 2 trục.
   - **Đồng bộ màu rê chuột (Hover Sync):** Khi rê chuột vào dòng, cả 9 ô cố định sticky và các ô cuộn đều đổi sang cùng một nền sáng nhẹ `#131c2e !important;`.
2. **Bảng Đơn Sắc Đồng Nhất (Monochromatic Unified Dark Theme):**
   - Loại bỏ hoàn toàn hiệu ứng vằn vện ngựa vằn (`nth-child(even)`).
   - Thiết lập một màu nền tối thống nhất duy nhất `#0b111e` cho toàn bộ container, table, headers, cells và thanh cuộn Webkit scrollbar, mang phong cách Institutional Terminal sang trọng.
3. **Tách Bạch 19 Cột Chỉ Số Độc Lập:**
   - Tách rời hoàn toàn trạng thái và chu kỳ, đồng thời phân tách toàn bộ chỉ số thành 19 cột độc lập: `STT`, `Mã CP`, `Trạng Thái`, `Chu Kỳ (Ngày Vào T0 • Ngày Đóng)`, `Giá Vốn`, `Giá Thoát/Live`, `Lãi/Lỗ PnL %`, `Cắt Lỗ (SL)`, `Chốt Lời (TP)`, `Điểm AI`, `Điểm IBD`, `RS 1M`, `Tích Lũy`, `Chu Kỳ RRG`, `Khối Ngoại`, `Tự Doanh`, `Nền POC (ATR)`, `Thanh Khoản`, `AI Chẩn Đoán & Quyết Nghị`.

### Tier 33 [ACCEPTED - ADR-032]: Cổng Thanh Toán T+2.5 Cho Lệnh Thoát, Nhãn Thắng TP1 & Cập Nhật Sổ Cái Khi TOP 0 (ADR-032)
1. **Quy tắc đóng lệnh theo T+2.5:** Vị thế khuyến nghị tại $T_0$ chỉ được đóng (`STOPPED_OUT`, `TP2_REACHED`) từ **13:00 phiên $T+2$**. Trước thời điểm đó:
   - Thủng SL → `status = ACTIVE`, `buy_permission = EXTENDED_NO_CHASING`, lời khuyên "⏳ THỦNG CẮT LỖ TRONG VÙNG ĐÓNG BĂNG T+2.5".
   - Chạm TP2 → `status = TP1_REACHED`, dời SL về hòa vốn, chờ hàng về mới chốt.
2. **Đáy dùng để xét cắt lỗ:** `min_price_since_settled` — đáy thấp nhất từ khi hàng về (phiên $T+2$ dùng thị giá, các phiên sau dùng `lowPrice` của phiên). `min_price_reached` và `mae_pct` vẫn là đáy toàn chu kỳ cho ML.
3. **Nhãn ML:** `target_win_binary = 1` khi $\max(P) \ge TP1$ trước khi bị cắt lỗ; khi hết hạn, `outcome_label = WIN_TP1` chỉ nếu đã chạm TP1, ngược lại `TIME_OUT`.
4. **Tính liên tục của sổ cái:** Mọi phiên quét có `record_history = True` đều cập nhật giá và trạng thái các vị thế đang mở, kể cả khi danh sách khuyến nghị mới rỗng (TOP 0).

### Tier 34 [ACCEPTED - ADR-033]: Dữ Liệu Trung Thực, Giá Thoát Lệnh & Sửa Công Thức (ADR-033)
1. **Không bịa dữ liệu:** Nguồn lỗi → rỗng / `0.0` / "N/A". Dữ liệu mẫu chỉ dùng khi token thuộc `_DUMMY_TEST_TOKENS`.
2. **Giá thoát:** `STOPPED_OUT` → $\min(SL, P)$; `TP2_REACHED` → $TP2$; `TIME_OUT` → $P$. `realized_pnl_pct` $= (exit - entry)/entry \times 100$; `pnl_pct` lệnh đóng = `realized_pnl_pct`.
3. **Net R:R:** $RR = \dfrac{TP2 - E - fee}{R + fee}$, $fee = 0.4\% \times E$.
4. **Volume Profile:** KL phiên $i$ phân bổ cho bin $b$ theo tỷ lệ $\dfrac{|[L_i, H_i] \cap b|}{H_i - L_i}$.
5. **Nến chưa đóng:** trước 15:00, nến của ngày hiện tại không vào ATR14, ADTV20, Volume Profile.
6. **Dòng tiền trung tính:** $-1.0 < F_{net} \le 0.5$ tỷ và Acc/Diss ∉ {D, E} → `TRUNG_TINH`.
7. **Rating thiếu:** không cộng điểm RS (×0.15), IBD (×0.20), Acc/Diss (+10).
8. **Sizing:** $shares = \lfloor \min(shares_{risk}, shares_{cap}) / 100 \rfloor \times 100$; $< 100$ → không mở vị thế.
9. **Cổng giờ quét:** ngày giao dịch, 08:45–20:00 giờ VN (trừ khi `--force`).

### Tier 35 [ACCEPTED - ADR-035]: Cổng Lọc Vào Lệnh 2 Tầng MUA / WATCHLIST
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-035`](decisions/ADR-035-two-tier-entry-gates-buy-watchlist.md), test: `tests/test_entry_gates_adr035.py`).

1. **Hàm quyết định duy nhất:** `evaluate_entry_gates(GateInput, EntryGatePolicy) -> GateDecision(tier ∈ {BUY, WATCHLIST, REJECT}, reason)` trong `src/collector/entry_gates.py`, dùng chung cho `FialdaScanner.scan_top_rockets` và `src.backtesting.gate_replay`.
2. **Cổng cứng (REJECT), theo thứ tự:** EPS TTM < 0 (`eps_am`) → giá < 6.0 nghìn đồng trừ A/B + IBD ≥ 70 (`penny_duoi_6k`) → CAMEL < 50 (`camel_yeu`) → $ADTV20 < 10$ tỷ (`thanh_khoan_duoi_10ty`) → $P < VAL - 1.2 	imes ATR_{14}$ (`thung_val`).
3. **Vị trí so với POC** ($d = (P - POC)/ATR_{14}$):
   - $-2.0 \le d \le 3.0$: đạt.
   - $3.0 < d \le 3.5$: WATCHLIST `keo_xa_poc`; $d > 3.5$: REJECT.
   - $-3.0 \le d < -2.0$ và `close_pos_in_range` $\ge 0.5$: WATCHLIST `gay_nen_duoi_poc`; còn lại REJECT.
4. **Phân phối** (`E` và (IBD < 65 hoặc `RUI_RO_XA` hoặc ngoại bán > 1 tỷ hoặc không phải `CHO_MUA_CHAN_SONG`), hoặc `RUI_RO_XA` với D/E): **không bao giờ là BUY**. WATCHLIST `phan_phoi_xa_hang` khi $P \ge 10$, ngoại bán ròng $\le 10$ tỷ, IBD ≥ 60 hoặc RRG $r \ge 99.5$ — bất kể cầu chì; không đủ → REJECT.
5. **Thanh khoản watchlist:** $ADTV20 \ge 10$ tỷ (bộ ADR-033: 25 tỷ và chỉ khi cầu chì bật).
6. **Danh sách hiển thị:** BUY sắp theo điểm, sau đó WATCHLIST sắp theo (điểm, IBD, RRG r) lấp đến `top_n`; WATCHLIST có `is_watchlist_only = True`, `watchlist_reason`, `buy_permission = EXTENDED_NO_CHASING`, không ghi sổ cái tín hiệu; `ranking_history.jsonl` có trường `watchlist`.
7. **Chẩn đoán:** `last_reject_reasons`, `last_reject_details` (mã → lý do), `last_watchlist_reasons`, `last_watchlist_details`; log `Cong loc <policy>: Pool N ma -> a ma MUA, b ma WATCHLIST. Ly do loai: … | Ly do watchlist: …`.
8. **Quay lui:** biến môi trường `NEIRO_ENTRY_GATE_POLICY=legacy` (workflow đọc từ Repository variable) → `LEGACY_ADR033_POLICY`.
9. **Replay:** `python -m src.backtesting.gate_replay --real-data` — pool thay thế từ OHLCV (Top 35 GTGD, đột biến GT, Top 25 RRG leading), giá T0 = đóng cửa, thoát lệnh trên nến ngày theo ADR-024/032 (T+1 đóng băng; T+2 xét giá đóng; từ T+3 True-Low SL khớp $\min(SL, Open)$; TP2 khi đã có hàng; time-stop theo `TimeStopPolicy` đang hiệu lực — ADR-036 từ 07/12/2026, `NEIRO_TIME_STOP_POLICY=legacy` để tái lập số liệu ADR-035 với ADR-024; tối đa 20 phiên; phí 0.4%); MDD = trung bình 30 hoán vị Monte Carlo của danh mục 5 vị thế × 20% NAV.

### Tier 36 [ACCEPTED - ADR-036]: Time-Stop Theo Xu Hướng VN-Index
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-036`](decisions/ADR-036-regime-aware-time-stop.md), test: `tests/test_time_stop_adr036.py`).

1. **Xu hướng thị trường (point-in-time):** $U_t = \mathbb{1}\left[C^{VNI}_t > \frac{1}{50}\sum_{k=0}^{49} C^{VNI}_{t-k}\right]$; ít hơn 50 phiên dữ liệu → $U_t$ = không rõ. Live: `VNMarketClient.get_index_daily_closes("VNINDEX")` mỗi lần quét → `SignalTracker.market_uptrend`.
2. **Luật tất toán** với $n$ = số phiên giao dịch thực từ T0, $g = (P - E)/E \times 100$:
   - $U_t$ = đúng: `TIME_OUT` khi $n \ge 7$ và $g < 0$.
   - $U_t$ = sai hoặc không rõ: `TIME_OUT` khi $n \ge 7$ và $g < 3$ (ADR-024).
   - Chỉ xét khi hàng đã về (ADR-032); mọi trường hợp vẫn đóng ở tối đa 20 phiên.
3. **Một nguồn sự thật:** `TimeStopPolicy.rule_for(U_t)` dùng chung cho `SignalTracker.evaluate_status_and_advice`, `gate_replay.simulate_t25_exit` (xu hướng tại chính phiên xét) và `WalkForwardCoordinator`.
4. **Quay lui:** `NEIRO_TIME_STOP_POLICY=legacy` → `LEGACY_ADR024_POLICY` (7 phiên & < 3% trong mọi trạng thái).
5. **Replay:** `python -m src.backtesting.gate_replay --real-data --compare-time-stop` in Win TP1, PnL ròng, SL%, thời gian giữ TB, NAV và MDD Monte Carlo của danh mục 5 vị thế × 20% NAV cho IS 2024–25 / OOS 2026 / toàn kỳ.

### Tier 37 [ACCEPTED - ADR-037]: Trượt Giá Theo Lệnh Nhỏ Lẻ Thật
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-037`](decisions/ADR-037-retail-order-slippage-estimate.md), test: `tests/test_retail_slippage_f8.py`).

1. **Bước giá:** HOSE $\text{tick}(P) = 10đ$ nếu $P < 10.000$, $50đ$ nếu $P < 50.000$, $100đ$ nếu $P \ge 50.000$; HNX/UPCoM $100đ$ (`vn_tick_size_vnd`).
2. **Lệnh tham chiếu:** $Q_{retail} = \max(\text{target\_shares}, 100)$ của `calculate_retail_t25_position_size(RETAIL_REFERENCE_NAV_VND = 100tr, P, SL)` với SL cấu trúc cuối cùng.
3. **Trượt giá 1 chiều so với giá giữa:**
   $$\text{Slippage}_{retail}(\%) = \frac{\tfrac12\,\text{tick}(P)}{P}\times 100 + 2.5\left(\frac{Q_{retail}}{ADV20}\right)^{0.6}$$
   `estimate_retail_slippage_pct`; ADV20 hoặc $Q \le 0$ → chỉ còn nửa bước giá; giá lỗi → 0.
4. **Gán sàn:** mã nằm trong Top HNX của Fialda → HNX, còn lại → HOSE (`FialdaCandidate.exchange`).
5. **Hiển thị:** `FialdaCandidate.slippage_est_pct` = trượt giá lệnh nhỏ lẻ, `retail_order_shares` = $Q_{retail}$; `max_shares_capacity` vẫn là sức chứa quỹ 10% ADV20 và được ghi nhãn "Sức chứa quỹ".
6. **Không tham gia quyết định:** không dùng trong cổng lọc, xếp hạng, SL/TP; chỉ hiển thị và làm feature ML `slippage_est_pct_t0` (đổi nghĩa từ 07/12/2026).

### Tier 38 [ACCEPTED - ADR-038]: Mỗi Khung Chỉ Quét Một Lần Dù Nhiều Nguồn Kích Hoạt
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-038`](decisions/ADR-038-single-scan-per-slot-across-triggers.md), test: `tests/test_scan_dedupe_p1_6.py`).

1. **Cổng trước khi quét** `should_run_scan(now, force)`: `--force` → quét; ngoài giờ giao dịch (ADR-033) → bỏ; lần quét trước **bắt đầu** cách `now` dưới `MIN_SCAN_INTERVAL_MINUTES = 20` phút → bỏ.
2. **Trạng thái** `data/last_scan.json` = `{"started_at": ISO giờ VN, "trigger": github.event_name}`; chỉ ghi sau khi quét xong (`record_scan_start`). Thiếu / hỏng / mốc ở tương lai → cho quét.
3. **Bỏ qua** = in lý do, ghi `skipped=true` vào `GITHUB_OUTPUT`, thoát 0 → workflow không commit, không deploy.
4. **Workflow:** concurrency group `scanner` chạy tuần tự + checkout `main` mới nhất (lần sau đọc được mốc của lần trước); `git add` từng file nếu tồn tại.

### Tier 39 [ACCEPTED - ADR-039]: Công Bố Hiệu Quả Thực Tế Từ Sổ Cái
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-039`](decisions/ADR-039-negative-expectancy-study-and-live-track-record-disclosure.md), test: `tests/test_track_record_p0_3.py`).

1. **Mẫu:** mọi tín hiệu `is_closed` trong kho `signal_history_ml.jsonl` (+ lệnh vừa đóng chưa lưu trữ, mỗi `signal_id` một lần).
2. **PnL mỗi lệnh:** `evaluate_t0_signal_quality_and_diagnosis(sig)["effective_pnl_pct"]` (chuẩn hóa theo giá thoát, cùng bảng vị thế).
3. **Thống kê:** n, PnL TB, KTC 95% = TB ± 1,96·sd/√n, % có lãi (PnL > 0), % `STOPPED_OUT`.
4. **Đã chứng minh kỳ vọng dương** ⇔ n ≥ 100 và cận dưới KTC 95% > 0; ngược lại hiện cảnh báo đỏ "CHƯA DƯƠNG … KHÔNG phải khuyến nghị đầu tư".
5. **Hiển thị:** dải `#track-record-notice` đầu dashboard, dòng trích dẫn đầu báo cáo Markdown và scorecard.

### Tier 41 [ACCEPTED - ADR-041]: Multi-Host Failover & `appId` Cho Fialda VIP API
> **Trạng thái:** `ACCEPTED & IMPLEMENTED` (xem [`ADR-041`](decisions/ADR-041-fialda-api-failover-and-appid.md), test: `tests/test_fialda_scanner.py`).

1. **Chuỗi host failover có thứ tự (`FialdaScanner.FALLBACK_BASE_URLS`):** `https://fwtapi3.fialda.com` → `https://fwtapi4.fialda.com` → `https://v2papi.fialda.com` (hỗ trợ ghi đè `FIALDA_API_URL` / `FIALDA_APP_ID`).
2. **Xác thực `appId`:** `login()` gửi kèm `"appId": "F7335346-0CB8-49A1-B9CB-A59504CBEF14"` tới `/api/TokenAuth/Authenticate`; khi nhận được `accessToken`, cập nhật `self.BASE_URL` theo host đang hoạt động để toàn bộ API dữ liệu sau đó dùng chung máy chủ sống.
3. **Chống spam khi sai mật khẩu:** gặp `HTTP 401/403` dừng ngay lập tức; chỉ failover khi timeout, lỗi mạng hoặc `404`/`5xx`.

