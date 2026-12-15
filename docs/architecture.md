# Architecture: Neiro-Stock-VN Architecture Overview

## 1. Toàn Cảnh Kiến Trúc Hệ Thống (System Architecture)

Neiro-Stock-VN được thiết kế theo mô hình kiến trúc phân lớp độc lập (Layered Decoupled Architecture), tối ưu hóa cho môi trường vận hành nhẹ (< 15MB), không yêu cầu hạ tầng server cồng kềnh, chạy mượt mà trên cả máy tính cá nhân lẫn môi trường CI/CD Cloud (GitHub Actions / Colab).

```mermaid
flowchart TD
    subgraph Data_Sources ["1. Data Ingestion Layer (Nguồn Dữ Liệu)"]
        D1["HOSE / HNX / UPCoM Price Feeds (OHLCV)"]
        D2["Financial Statements (BCTC Q/Y, IFRS/VAS)"]
        D3["Foreign & Prop Net Flow (Khối Ngoại & Tự Doanh)"]
        D4["HNX Derivatives VN30F1M (Sổ Lệnh & Basis)"]
        D5["Macro & SBV Policy (T-Bills, OMO, Lãi suất)"]
    end

    subgraph Quant_Engines ["2. Quantamental Core Processing"]
        FE["Fundamental Engine\n- Piotroski F-Score (0-9)\n- Core EPS & Sales Growth\n- CFO/NI Quality Ratio\n- Historical PE/PB Banding"]
        ME["Microstructure Engine\n- Volume Profile (POC, HVN, LVN)\n- Value Area (VAH, VAL 70%)\n- Order Flow Imbalance (OFI)\n- Large Block Tracker (>= 100k)"]
        SE["Sector & Macro Engine\n- Relative Rotation Graph (RRG)\n- RS-Ratio & RS-Momentum\n- Market Breadth (MA20/50/200)\n- Leading/Lagging Matrix"]
        DE["Derivatives Basis Engine\n- Basis = VN30F1M - VN30\n- Contango / Backwardation Tracker\n- T+2.5 Beta Hedge Calculator"]
    end

    subgraph Risk_Orchestrator ["3. Execution & Risk Engine"]
        RE["Risk Engine\n- Liquidity & Capacity Sizer (ADTV20 >= 15-30T)\n- Nonlinear Slippage Model (Almgren-Chriss)\n- Volatility-Adjusted ATR Sizing\n- Rolling Inventory Manager (T+0 Cushion)\n- Margin Call Buffer & Force Sell Radar"]
        ST["Signal Tracker & Anti-FOMO Guard\n- Background Price & Signal Ledger\n- T0 Pivot Anchoring & Return Drift\n- Chasing Prevention (> +5% CẤM MUA ĐUỔI)\n- Break-Even Stop Ratchet at TP1"]
    end

    subgraph Storage_Audit ["4. Background Ledger, Cloud Sync & Audit (ADR-009 & ADR-011)"]
        LEDGER[("Active Signal Ledger\ndata/active_signals.jsonl")]
        ML_DATA[("ML Signals Dataset\ndata/ml_signals_dataset.csv")]
        SCORECARD["Advisory Scorecard Report\ndata/advisory_scorecard.md\n(GitHub Step Summary)"]
        GS_CLIENT["GoogleSheetsLedgerClient\n(Apps Script Webhook)"]
        GSHEET[("Google Sheets Online DB\n& Looker Studio Analysis")]
    end

    subgraph HUD_Presentation ["5. Tactical HUD Terminal Layer (Public Web)"]
        HUD["Plotly Interactive Dark Terminal\n- Multi-Panel Volume Profile\n- Screener Ranked Table\n- RRG Quadrant Radar\n- Auto-Reload & Live Countdown Timer (60s)"]
        OUT["HTML Web Exports & GitHub Pages\n(exports/index.html)"]
    end

    D1 & D2 --> FE
    D1 & D3 & D4 --> ME
    D1 & D5 --> SE
    D1 & D4 --> DE

    FE & ME & SE & DE --> RE
    RE --> ST
    ST --> LEDGER
    ST --> ML_DATA
    ST --> SCORECARD
    ST --> GS_CLIENT
    GS_CLIENT --> GSHEET
    RE --> HUD
    HUD --> OUT
```

---

## 2. Chi Tiết Các Tầng Xử Lý (Layer Breakdown)

### 2.1. Tầng Thu Thập & Chuẩn Hóa Dữ Liệu (`src/collector/`)
- **`vn_market_client.py`:** Đầu mối tích hợp API dữ liệu chỉ số cơ sở (`VN30`, `VNINDEX`), phái sinh (`VN30F1M`) và dòng tiền định chế qua `requests.Session` Keep-Alive kèm `HTTPAdapter` & `Retry` (ADR-018). Chỉ gọi đúng các endpoint hợp lệ trên DNSE Entrade và tự động failover sang VPS Live Datafeed cho `VN30F1M` khi cần.
- **`data_loader.py`:** Làm sạch dữ liệu, xử lý các sự kiện chia tách cổ tức, tăng vốn, thưởng cổ phiếu; chuyển đổi cấu trúc BCTC chuẩn VAS về dataclasses định lượng nhất quán.
- **`fialda_scanner.py`:** Khai thác chuyên sâu hệ thống **Fialda VIP Expert & Swagger API** (529 endpoints):
  - Tự động xác thực JWT Token (`/api/TokenAuth/Authenticate`) với chu kỳ hiệu lực 24 giờ trên kết nối `requests.Session` Keep-Alive (`pool_maxsize=16`, tự động retry `429/5xx`).
  - **Cơ chế Chuẩn hóa Bí Mật & Lọc Ký Tự Ẩn (ADR-007):** Tự động loại bỏ khoảng trắng, dấu xuống dòng ẩn (`\r\n`) và ngoặc kép ngoài từ biến môi trường CI/CD, ngăn ngừa hoàn toàn lỗi xác thực giả.
  - **Hệ thống Cảnh báo Đa Tầng & Liên Thông Dự Phòng 3 Nguồn (ADR-005, ADR-007 & ADR-018):** Liên thông dự phòng hai chiều giữa Fialda (`GetStockInfos`, `TradingView/GetOHLC`), DNSE Entrade (`chart-api/v2/ohlcs`) và VPS Batch Datafeed (`getliststockdata`), đọc chuẩn `DailyStatistic.avgVol20D` đảm bảo dữ liệu OHLCV và thanh khoản ADTV20 luôn liền mạch.
  - Thu thập tín hiệu AI Expert: Chờ Mua Chân Sóng (`GetTinHieuChoMuaNew`), Đột biến Giá trị giao dịch (`GetTinHieuDotBienGiaTri`), kết hợp dữ liệu Tự doanh thực tế toàn sàn & từng mã qua `Market/GetTuDoanhV2` (ADR-018).
  - Trích xuất hàng loạt bộ chỉ số định chế IBD O'Neil qua `Expert/GetExpertAZ` (>310 mã trong 1 request `~0.1s`), chỉ gọi bổ sung `GetExpertRating` cho các mã ngoài danh sách, triệt tiêu hoàn toàn hiện tượng nghẽn TLS Handshake.
  - Tự động phân luồng BCTC Kết quả kinh doanh 4 quý theo đúng chuẩn kế toán ngành (`GetFS_IncomeStatement_Bank` cho TOI/PPOP Ngân hàng, `_Security` cho CTCK, `_Insurance` cho Bảo hiểm, `_General` cho Sản xuất/Thương mại) và tra cứu liên hoàn `GetUpcomingEvents -> GetRecentEvents` không sinh sự kiện giả khi online (ADR-018).
  - Nạp toàn bộ ma trận luân chuyển dòng tiền RRG 1,530 mã toàn thị trường (`GetRRGData`).
  - Lọc đa biến chọn lọc **Top 20 Siêu cổ phiếu bứt phá chân sóng** (khung 1 tháng, biên lợi nhuận kỳ vọng $+20\% - +35\%$, cắt lỗ cấu trúc T+2.5 $[-4.5\%, -7.5\%]$).
- **`ranking_history.py`:** Bộ theo dõi và lưu trữ lịch sử xếp hạng chuỗi thời gian (Ranking History Tracker):
  - Ghi nhận snapshot Top N vào `data/ranking_history.jsonl` với cơ chế Rolling Window tự động cắt tỉa (tối đa 500 bản ghi $\sim 35\text{ KB}$, Zero-Waste $< 15\text{MB}$).
  - Cơ chế **Session Debounce 30 phút**: tự động nhận diện các lần quét liên tiếp trong cùng phiên để tránh làm nhiễu dữ liệu, duy trì mốc so sánh với phiên giao dịch liền trước thực tế.
- **`google_sheets_client.py` (`GoogleSheetsLedgerClient` - ADR-011):** Đồng bộ Sổ Cái Trực Tuyến & Dữ Liệu Machine Learning:
  - Đồng bộ tự động 100% lên **Google Sheets** qua cơ chế Google Apps Script Webhook siêu nhẹ (< 100 dòng code, chỉ dùng `requests` có sẵn, 0 MB cài đặt ngoài).
  - Tự động ghi nhận toàn bộ Feature Vector tại $T_0$ và cập nhật diễn biến giá theo chu kỳ $T+2.5$ đến $T+20$ phục vụ phân tích trực quan qua **Google Looker Studio** và huấn luyện mô hình Machine Learning.
  - Khiên chắn cách ly kiểm thử (`PYTEST_CURRENT_TEST`): Ngăn ngừa 100% dữ liệu mock từ unit tests làm sai lệch lịch sử xếp hạng thực tế.
  - Tính toán biến động thứ hạng ($\Delta Rank$): thăng hạng `↗ +N`, tụt hạng `↘ -N`, giữ hạng `=`, hoặc bứt phá mới `🆕 MỚI`.

### 2.2. Tầng Định Lượng Cơ Bản (`src/fundamental_engine/`)
- **`screener.py`:** Bộ lọc đa biến lọc ra Top $10\% - 15\%$ doanh nghiệp chất lượng cao nhất toàn sàn:
  - Lọc sơ bộ vốn hóa: Market Cap $\ge 1,000$ tỷ VND, Khối lượng trung bình 20 phiên $\ge 200,000$ cp/phiên (loại bỏ cổ phiếu penny thanh khoản rác).
  - Điểm số tài chính Piotroski F-score $\ge 7/9$.
  - Chất lượng dòng tiền: $CFO / Net Income > 1.0$.
- **`valuation.py`:** Tính toán dải định giá phân vị lịch sử 3 năm (P/E Percentile Band, P/B Percentile Band), xác định vùng tích lũy rẻ định chế.

### 2.3. Tầng Cấu Trúc Vi Mô & Sổ Lệnh (`src/microstructure_engine/`)
- **`volume_profile.py`:** Thuật toán phân rã khối lượng giao dịch tích lũy theo từng bước giá (Price Bins):
  - Tính toán chính xác mức giá Point of Control (POC).
  - Vùng giá trị Value Area (VAH, VAL) chiếm $70\%$ khối lượng giao dịch.
  - Phân loại High Volume Nodes (HVN - Thành trì phòng ngự) và Low Volume Nodes (LVN / Air Pockets - Vùng chân không thanh khoản kích hoạt đà rơi/tăng tốc).
- **`order_flow.py`:** Đo lường tỷ lệ lệnh mua chủ động vs. bán chủ động ($OFI$), quét các lệnh khớp lô lớn $\ge 100,000$ cổ phiếu để xác định sự xuất hiện của Big Boys.
- **`basis_tracker.py`:** Theo dõi chênh lệch Basis giữa hợp đồng tương lai VN30F1M và chỉ số VN30 Index, nhận diện trạng thái Contango / Backwardation để dự báo điểm đảo chiều của thị trường cơ sở.

### 2.4. Tầng Luân Chuyển Ngành & Vĩ Mô (`src/sector_engine/`)
- **`rrg_rotation.py`:** Tính toán ma trận Relative Rotation Graph (RRG) cho 12 nhóm ngành chủ lực của nền kinh tế Việt Nam (Ngân hàng, Bất động sản, Thép, Chứng khoán, Bán lẻ, Hóa chất, Dầu khí, Đầu tư công, Điện nước, CNTT, Thủy sản, Dệt may).
  - Phân loại ngành vào 4 góc phần tư: Leading, Weakening, Lagging, Improving.
- **`market_breadth.py`:** Đo lường độ rộng thị trường (tỷ lệ cổ phiếu trên MA20, MA50, MA200, đường Advance-Decline Line) để phát hiện sớm các hiện tượng "kéo trụ xả danh mục" (Green Index - Red Market).

### 2.5. Tầng Quản Trị Rủi Ro & Vị Thế T+2.5 (`src/risk_engine/`)
- **`liquidity_sizer.py`:** Bộ lọc thanh khoản và mô hình sức chứa danh mục quy chuẩn Quỹ:
  - Sàng lọc ADTV20 $\ge 15.0 - 30.0$ tỷ đồng/phiên (loại bỏ hoàn toàn cổ phiếu penny/illiquid).
  - Khống chế quy mô vị thế không quá $10\% - 15\%$ ADV20, làm tròn chuẩn lô 100 cổ phiếu, kiểm soát thời gian thanh lý an toàn trong chu kỳ T+2.5 ($ExitDays \le 1.0$ ngày).
  - Ước lượng trượt giá phi tuyến theo quy mô lệnh: $\text{Slippage} = \text{Spread} + k \times (\text{Size}/\text{ADTV})^\alpha$, phát tín hiệu cảnh báo trực tiếp trên Terminal khi quy mô vượt sức chứa chịu đựng.
  - Chấm điểm thanh khoản đa biến (0 - 100 điểm) phân cấp độ an toàn dòng tiền.
- **`trailing_stop.py`:** Quản trị rủi ro động, chốt lời cơ học & cảnh báo phơi nhiễm T+2.5:
  - Initial Stop Loss chuẩn Swing Low và ATR(14) khống chế rủi ro $[-3\%, -7\%]$. Đơn vị rủi ro chuẩn: $1R = \text{Entry} - \text{Stop Loss}$.
  - Break-Even Ratchet: Nâng Stop Loss lên giá vốn hòa vốn khi lợi nhuận đạt $\ge 1.5R$.
  - Chandelier Trailing Exit: Bám sát đỉnh $\max(\text{Current Stop}, \text{Peak} - 2.0 \times \text{ATR}_{14})$.
  - Tỷ lệ Vàng Risk/Reward: TP1 chốt 50% tại $+1.5R$, TP2 gồng 50% tại $+2.5R$ ($R:R \ge 1:2.5$).
  - Radar cảnh báo rủi ro "Vùng Đóng Băng T+0 đến T+2" cho cổ phiếu cơ sở dựa trên Basis VN30F1M và Độ rộng thị trường.
- **`position_sizer.py`:** Tính toán quy mô giải ngân an toàn dựa trên rủi ro biến động $ATR(14)$ của cổ phiếu, khống chế mức lỗ tối đa cho mỗi vị thế không vượt quá $1.5\% - 2.0\%$ tổng NAV tài khoản.
- **`t25_manager.py`:** Quản trị vòng quay hàng sẵn có (Rolling Inventory), thiết lập cơ chế khóa lợi nhuận hoặc phòng hộ danh mục bằng HĐTL VN30F1M khi thị trường vi phạm các mốc thanh khoản trọng yếu.
- **`signal_tracker.py` (`SignalTracker` - ADR-009):** Sổ Cái Tín Hiệu Ngầm & Rada Chống Mua Đuổi (Anti-FOMO Guard):
  - Chạy ngầm 100% trên GitHub Actions (không hiển thị lên Web Dashboard), lưu trữ tại `data/active_signals.jsonl`.
  - Neo giữ mốc Giá Khuyến Nghị Ban Đầu ($T_0$), đo lường tỷ lệ trượt giá lũy kế $\Delta\%$ và số ngày nắm giữ chu kỳ T+2.5 sau 4-5 ngày.
  - Phán quyết tư vấn tự động: $\le +3\%$ (`BUY_OK` - Vùng mua chuẩn), $+3.1\% \rightarrow +5\%$ (`BUY_CAUTION` - Vùng với thăm dò $\le 30\%$), $> +5\%$ (`EXTENDED_NO_CHASING` - Quá điểm mua, TUYỆT ĐỐI CẤM MUA ĐUỔI để tránh bẫy kẹp T+2.5).
  - Tự động nâng Stop Loss lên giá hòa vốn khi đạt TP1, xuất bản tệp đối chiếu ngầm `data/advisory_scorecard.md` và cung cấp API truy vấn tư vấn `get_advisory(symbol)`.

### 2.6. Tầng Kiểm Định Quá Khứ (`src/backtesting/`)
- **`models.py`:** Cấu trúc dữ liệu mô phỏng khớp lệnh: `Exchange` (HOSE 7%, HNX 10%, UPCoM 15%), `PriceBand`, `SettlementBatch`, `Position`, `TradeRecord`, `BacktestConfig`, `BacktestResult`.
- **`engine.py` (`T25BacktestEngine`):** Lõi mô phỏng thực thi lệnh với ràng buộc khắt khe của TTCK Việt Nam:
  - Hàng đợi `SettlementQueue`: Mua tại $T$ chỉ được bán từ chiều ngày $T+2$ (hoặc từ $T+3$ trở đi).
  - Kiểm tra biên độ trần/sàn: Từ chối lệnh mua nếu vượt trần (trắng bên bán), từ chối lệnh bán nếu dưới sàn (mất thanh khoản).
  - Khấu trừ chi phí thực tế: $0.15\%$ phí mua, $0.15\%$ phí bán $+ 0.10\%$ thuế bán chứng khoán (tổng $0.40\%$).
  - Khớp lệnh tại $t+1$ (giá Open/ATO) để triệt tiêu hoàn toàn Look-ahead Bias.
- **`point_in_time.py` (`PointInTimeDatabase`):** Đảm bảo BCTC chỉ được đưa vào tính Piotroski F-score và CAMEL sau ngày nộp chính thức (`filing_date`), triệt tiêu Point-in-Time Bias.
- **`metrics.py`:** Bộ công thức toán học đo lường hiệu suất định chế: CAGR, Sharpe, Sortino, Max Drawdown, Calmar, Win Rate, Profit Factor, Walk-Forward Efficiency (WFE).
- **`historical_data.py` (`fetch_real_historical_market_data_2024_2026` — ADR-026):** Tải dữ liệu OHLCV 2023–2026 từ Entrade API trực tiếp trên RAM, căn chỉnh trục ngày VNINDEX, tính OFI và ref_price causal, 0 byte file rác.
- **`walk_forward.py` (`WalkForwardCoordinator` — ADR-026):** Điều phối kiểm định độc lập giữa tập In-Sample (2021-2023) và Out-of-Sample (2024-2026); hỗ trợ bóc tách từng năm 2024, 2025, 2026 và toàn kỳ 3 năm kết hợp quy tắc ADR-024 (`True Low SL`, `TP1 Breakeven`, `Time-Stop T+7`).

### 2.7. Tầng Chuẩn Hóa & Thẩm Định Machine Learning (`src/ml/` — ADR-022)
- **`preprocessor.py` (`MLSignalPreprocessor`):** Bộ tiền xử lý định lượng thuần Python/NumPy/Pandas siêu nhẹ (< 15KB):
  - Phân lập và loại bỏ nhiễu dữ liệu cũ `v1_legacy`, chỉ giữ mẫu chuẩn `v2` khi huấn luyện mô hình.
  - Khử ngoại lai phân vị **Winsorization (1% – 99%)** cho các trường tài chính đuôi nặng.
  - Chuẩn hóa **Robust Scaling** theo Median/IQR chống méo lệch phân phối do biên độ sàn HOSE/HNX.
  - Tính toán trọng số mẫu **Class Weights** cân bằng tỷ lệ nhãn lệch 95:5.
  - Phân chia **Purged Time-Series Train-Test Split** kèm khoảng đệm thanh toán T+2.5 ngăn chặn Lookahead Leakage.
- **`dataset_validator.py` (`MLDatasetValidator`):** Bộ kiểm toán tự động độ sẵn sàng huấn luyện ML, đo lường khoảng thiếu hụt mẫu (Sample Size Gap so với chuẩn $\ge 500$ mẫu), tỷ lệ Schema Drift và độ hoàn thiện đặc trưng V2.
- **`scripts/evaluate_system_and_ml.py`:** Công cụ kiểm toán 3 tầng 1-click tự động xuất báo cáo toàn diện tại `reports/system_and_ml_evaluation.md`.

### 2.8. Tầng Giao Diện Tác Chiến (`src/hud/`)
- **`terminal.py`:** Sinh mã nguồn HTML tương tác đa tab hoàn chỉnh, hỗ trợ Dark Mode hiện đại, bao gồm:
  - **Cơ chế Cập Nhật Giá Live Ticker 30s & Đồng Bộ Hóa Toàn Diện (ADR-008, ADR-010, ADR-012 & ADR-016B):**
    - **Live Dynamic Price & Stats Polling (Client-Side 30s):** Định kỳ mỗi 30 giây (`setInterval(fetchLivePrices, 30000)`), JavaScript tự động kéo dữ liệu khớp lệnh trực tiếp từ Public Datafeed VPS (`https://bgapidatafeed.vps.com.vn/getliststockdata/`, CORS `*`), tự động cập nhật số liệu giá khớp, `% Biến động` đổi màu chuẩn Sở Giao dịch (Xanh lá / Đỏ / Tím trần / Xanh lam sàn / Vàng tham chiếu), và cập nhật nhãn `🟢 Live VPS: HH:MM:SS (30s)`.
    - **Khử Lệch Dấu Biến Động Hai Tầng (ADR-016B):** Khắc phục đặc thù API VPS trả về `ot` và `changePc` dưới dạng độ lớn tuyệt đối (luôn dương); chuẩn hóa dấu âm khi $lp < r$ ngay tại data mapper và khóa đồng bộ tuyệt đối tại tầng DOM presentation, ngăn chặn triệt để tình trạng cổ phiếu giảm điểm hiển thị tiền tố `+`.
    - **Đồng Bộ Hóa Động 4 Thẻ Chỉ Số Header & Chuẩn Đơn Vị VPS `1e6` (ADR-012 & ADR-018):** Xóa bỏ hoàn toàn hardcode; chuẩn hóa phép chia `fBValue/fSValue` (đơn vị `1,000 VND`) cho `1e6` ra đúng `Tỷ VND` kèm `{ cache: 'no-store' }`, định danh tường minh Thẻ `Khối Ngoại Ròng: Rổ Top vs. Toàn Sàn` hiển thị song hành số liệu Rổ Top và Toàn sàn VN-Index kèm độ lệch $\Delta \text{Flow}$ và ma trận 4 trạng thái (`SIÊU SÓNG`, `ĐÃI CÁT TÌM VÀNG`, `KÉO TRỤ`, `ÁP LỰC XẢ`), đồng bộ trực tiếp cả từng ô `.live-foreign` trên cột `Khối Ngoại` lẫn Thẻ Header Smart Money, Độ rộng danh mục và Ngành dẫn dắt RRG.
    - **Đánh Giá Lại Vùng Mua / Cắt Lỗ Thời Gian Thực:** Tự động kích hoạt cảnh báo `MUA ĐUỔI ⚠️`, `CHẠM SL 🔴`, `ĐẠT TP1 🎯` trực tiếp trên bảng khi thị giá biến động.
    - **Bộ Đếm Ngược 5 Phút (300s):** Hiển thị trực quan `🔄 Tự làm mới: 300s` cùng nút `⚡ Tải lại ngay` và cơ chế Cache-Busting (`_t=Date.now()`), kết hợp `<meta http-equiv="refresh" content="300">` dự phòng.
    - **Local Watcher Daemon (`--watch`):** Cung cấp cờ chạy ngầm trên máy trạm (`python -m src.hud.terminal --watch --interval 300`) tự động tái tạo dashboard mỗi 5 phút.
  - Tab 1: Top 20 Siêu Cổ Phiếu Chân Sóng với thiết kế 15 cột trực quan vừa vặn 100% màn hình không cần cuộn ngang: tách biệt hoàn toàn giữa `Thanh Khoản (ADTV20)`, `Chuẩn Quỹ (Lô Max/Trượt)`, `Điểm IBD`, và `Tích Luỹ (A-E)`; Cột `Kỳ Trước` hiển thị ổn định `#cũ (+N)` dựa trên cơ chế Session Debounce 30 phút kết hợp Fallback Lịch Sử (mã tạm rớt khỏi Top 20 sẽ so sánh với rank lần xuất hiện cuối cùng thay vì gán nhãn MỚI sai lệch). Bảng Xếp Hạng Định Lượng Cơ Bản (Piotroski F-Score).
  - Tab 2: Sổ Cái Vị Thế Khuyến Nghị & Theo Dõi Lãi/Lỗ PnL T+ Tracker (Sắp xếp mặc định theo ngày mua gần nhất T0 lên đầu để bám sát chu kỳ hàng về; theo dõi trực tiếp % lãi/lỗ theo chu kỳ T+0 đến T+k, giá vốn bất biến, trailing stop hòa vốn khi đạt TP1; cơ chế tự động rời bảng khi hoàn thành mục tiêu toàn vòng TP2; đồng bộ live PnL thời gian thực từ VPS).
  - Tab 3: Bảng Định Lượng Ngân Hàng Thương Mại CAMEL & Basel II/III.
  - Tab 4: Báo Cáo Kết QuẢ Kinh Doanh BCTC & Tin Tức Doanh Nghiệp Spotlight.
  - Hệ thống Tab Navigation tương tác chuyển đổi mượt mà không cần tải lại trang.
- **`quant_search.py` (Quant Quick-Check Search Engine — ADR-021):**
  - **Kiến trúc Pre-Computed Snapshot Client-Side JS:** Khi sinh HTML Terminal, tự động xuất sẵn snapshot dữ liệu siêu nhẹ (`QUANT_SEARCH_SNAPSHOT`) chứa toàn bộ vũ trụ cổ phiếu theo dõi và track record.
  - **Tìm kiếm tức thì trên RAM trình duyệt (< 1ms, 0% tải server):** Khách hàng nhập bất kỳ mã cổ phiếu nào (hoặc click các nút gợi ý TCH, SSI, HPG, FPT...) để xem chẩn đoán Cổng mua Tier 21, RS 1M, F-Score, IBD Composite, Tích lũy Order Flow, Động lượng RRG, Dòng tiền Cá mập và Thống kê Thắng/Thua quá khứ.
  - **Anti-Junk Guard:** Cảnh báo đỏ đối với mã ngoài danh mục hoặc thanh khoản yếu (< 15 tỷ; từ ADR-035 dùng chung ngưỡng MUA của `entry_gates`, mặc định 10 tỷ), bảo vệ an toàn vốn tuyệt đối.

### 2.8. Tầng Tự Động Hóa & Đám Mây CI/CD (`.github/workflows/`)
- **`ci.yml` (CI Quality Gate):** Tự động kiểm định trên mọi Pull Request và Push to `main`:
  - Khắc phục triệt để lỗi type annotation trên Python 3.12 Linux runner (ADR-007).
  - Kiểm thử 100% pytest suite (128/128 tests passed).
  - Kiểm tra tự động giới hạn dung lượng Zero-Waste (< 15MB).
- **`scanner_and_pages.yml` (Scanner & Pages Deploy):** Quy trình tự động hóa tác chiến 24/7 trên GitHub Actions:
  - **Tối ưu hóa Lập lịch POSIX (ADR-007):** Quét định kỳ 30 phút trong phiên và bổ sung 2 mốc đóng băng dữ liệu cuối ngày (`15,45 2,3,4 * * 1-5`, `15,45 6,7 * * 1-5`, `5 8 * * 1-5`, `30 10 * * 1-5` - 17:30 VN, `0 12 * * 1-5` - 19:00 VN EOD Final Smart Money), chống nghẽn hàng đợi scheduler.
  - Hỗ trợ `workflow_dispatch` cho phép kích hoạt thủ công từ điện thoại hoặc máy trạm bất kỳ lúc nào.
  - Đăng nhập Fialda VIP qua GitHub Secrets với cơ chế khử nhiễu chuỗi bí mật tự động (ADR-007), quét Top 20 và sinh giao diện HTML.
  - **Sổ Cái Tín Hiệu Ngầm, Ma Trận Dòng Tiền Kép & Xuất Bản ML Dataset (ADR-009 & ADR-011):**
    - Cập nhật `data/active_signals.jsonl` và tự động đính kèm `data/advisory_scorecard.md` trực tiếp vào **GitHub Step Summary**, báo cáo hiệu suất T+0 đến T+5 và kích hoạt radar chống mua đuổi.
    - **Ma Trận Dòng Tiền Kép (Dual Flow Matrix):** Phân loại 4 trạng thái dòng tiền định chế (`SIEU_SONG`, `NOI_CAN_HANG`, `NGOAI_DO_GIA`, `RUI_RO_XA`), nhận diện chính xác các pha Quỹ nội lớn gom cân hàng giá thấp khi ngoại bán ròng.
    - **Google Sheets & Looker Studio Sync:** Đồng bộ tự động danh mục khuyến nghị lên Google Sheets qua Apps Script Webhook siêu nhẹ, kết nối trực tiếp Looker Studio Dashboard hoàn toàn miễn phí.
    - **Xuất Bản ML Dataset:** Tự động tạo và đồng bộ phẳng [data/ml_signals_dataset.csv](file:///c:/Users/Daniel/Documents/My-Projects/Neiro-Stock-VN/data/ml_signals_dataset.csv) cho phép huấn luyện mô hình Machine Learning trên Google Colab.
  - Xuất bản bảng kết quả tức thì vào **GitHub Step Summary** trên ứng dụng di động.
  - Tự động deploy dashboard lên **GitHub Pages** (`exports/index.html`) với tính năng tự động làm mới và bộ đếm lùi thời gian thực (ADR-008).

### 2.9. Tầng Chuẩn Hóa Kiểm Thử Dashboard Đa Tầng & Column Domain Verification (ADR-013)
- **Bộ Kỹ Năng Độc Quyền `multi-layer-dashboard-audit`:** Định hình giao thức kiểm thử 3 tầng độc lập trước khi nghiệm thu bất kỳ giao diện Dashboard nào:
  1. *Tầng 1 (Presentation & Stream):* Không hardcode thẻ KPI, hỗ trợ Live Ticker 30s, đúng bảng màu sàn chuẩn.
  2. *Tầng 2 (Data Pipeline & Continuity):* Session Debounce 30 phút, Test Pollution Guard, Rolling Window bảo tồn bộ nhớ.
  3. *Tầng 3 (Column-by-Column Domain Logic):* Kiểm tra bản chất nghiệp vụ từng cột từ trái qua phải, fallback lịch sử đa phiên cho cột biến động `Kỳ Trước`, tuyệt đối không gán nhãn `MỚI` sai lệch.
- **Thử Nghiệm Investor Persona Test:** Đảm bảo toàn bộ chỉ số trực quan và phản ánh trung thực thực tế giao dịch T+2.5 của nhà đầu tư.

### 2.10. Tầng Kiểm Thử Chuyên Nghiệp & Khắc Phục Lỗi Hệ Thống Toàn Diện (ADR-014)
- **Bộ Kiểm Thử QA Chuyên Sâu (`tests/test_qa_professional_audit.py`):**
  - Khắc phục triệt để xung đột múi giờ aware/naive và mở rộng hỗ trợ định dạng ISO 8601 trong `RankingHistoryTracker`.
  - Khôi phục tính toàn vẹn của tỷ số CFO/NI và mác Định chế trong `screener.py` khi doanh nghiệp bị lỗ ròng (Net Loss).
  - Khắc phục lỗi ghi đè ngày mua đầu tiên của thuật toán FIFO bán nhiều lô trong `T25BacktestEngine`, bảo toàn chính xác chu kỳ nắm giữ `holding_days`.
  - Bổ sung cơ chế phòng vệ chống chia cho 0 trong `SignalTracker` khi giá khuyến nghị ban đầu `entry_orig <= 0`.
  - Chuẩn hóa tiêu đề thẻ Card 3 thành **"Độ Rộng Danh Mục Dẫn Dắt"**, phân định phạm vi tính toán dòng tiền ngoại trong Client JS theo đúng bảng Top Super Stocks (`#top-stocks-table`), và kích hoạt tính năng tự động phục hồi huy hiệu `VÙNG MUA 🟢` khi thị giá quay về vùng an toàn.
### 2.11. Tầng Khử Nghẽn Lập Lịch & Phòng Vệ Client Live Stream (ADR-015)
- **Khử Nghẽn Hàng Đợi GitHub Actions (Scheduler Decollision):** Chuyển dịch toàn bộ các mốc cron sang phút lệch (`:18`, `:48`, `:08`, `:35`) thay vì các mốc tròn phổ biến (`:00`, `:15`, `:30`, `:45`) nhằm tránh tình trạng bị GitHub Scheduler drop hoặc delay hàng tiếng đồng hồ do quá tải bot toàn cầu.
- **Phòng Vệ Client Live Stream (WAF HTML Guard):** Tăng cường hàm JavaScript `fetchLivePrices()` tại Dashboard để kiểm tra dữ liệu trước khi parse JSON, ngăn chặn triệt để tình trạng máy chủ ngoài trả về mã HTML lỗi (WAF / Rate limit) khiến client bị rơi vào trạng thái `Offline` đóng băng.
- **Đồng Bộ Hoàn Toàn Nhánh Main** *(đã thay thế bởi ADR-033/ADR-040: HTML chỉ deploy sang `gh-pages`, không commit vào `main`)*: Bổ sung `exports/index.html` và `exports/404.html` vào quy trình commit tự động của GitHub Actions, đảm bảo nhánh `main` và nhánh `gh-pages` luôn luôn đồng nhất số liệu quét mới nhất.

### 2.12. Tầng Kích Hoạt Tự Động Qua External Cron Webhook Dispatch & Cloudflare Worker (ADR-016)
- **Mở Rộng Giao Thức Kích Hoạt Đa Nguồn:** Bổ sung sự kiện `repository_dispatch` (types: `[external_scan, fialda_scan]`) vào `.github/workflows/scanner_and_pages.yml`, cho phép nhận tín hiệu kích hoạt quét từ bất kỳ nền tảng cron bên ngoài nào thông qua GitHub REST API.
- **Cloudflare Worker Serverless Cron (`scripts/cloudflare_worker_cron.js`):** Script triển khai trên Cloudflare Workers Free Tier (100.000 req/ngày), kích hoạt đúng từng giây với độ trễ 0s và không phụ thuộc vào hạ tầng native scheduler của GitHub.
- **CLI Dispatch Độc Lập (`scripts/trigger_scan.py`):** Cung cấp công cụ dòng lệnh tiêu chuẩn (zero dependencies) hỗ trợ gửi yêu cầu dispatch qua cả 2 giao thức `repository_dispatch` và `workflow_dispatch`.
- **Bộ Hướng Dẫn Cấu Hình Webhook 0-Code (`docs/guides/EXTERNAL_CRON_SETUP.md`):** Tài liệu hóa chi tiết cách kết nối dịch vụ `cron-job.org` với GitHub Fine-Grained Personal Access Token (PAT).

### 2.13. Tầng Bảo Vệ Nhà Đầu Tư Nhỏ Lẻ T+2.5, Hợp Nhất Neo T0 Anti-FOMO & Khóa Sàn Trung Thực (ADR-017 — Accepted)
- **Thanh lọc Dữ liệu & Cổng chặn Đu đỉnh Pre-T0 (`fialda_scanner.py`, `volume_profile.py`):** Xóa bỏ số liệu dòng tiền nội tự nhân `1.5x`, khôi phục cảnh báo `RUI_RO_XA`, tính `ADTV20` 20 phiên thực tế và loại bỏ các mã phân phối nặng `Acc/Diss = E` hoặc đã kéo quá xa `POC > 2.5 * ATR(14)`.
- **Cắt lỗ Cấu trúc Chịu nhiệt T+2.5 & Cầu chì Độ rộng Vĩ mô (`trailing_stop.py`, `market_breadth.py`, `vn_market_client.py`):** Cá thể hóa SL trong biên `[-4.5%, -7.5%]` theo $\sqrt{2.5} \times \text{ATR}_{14}$ và nền `VAL`, bù phí/thuế `0.40%` vào `TP1/TP2`; tự động kích hoạt banner đỏ `⛔ CẦU CHÌ T+2.5: TẠM NGỪNG MUA MỚI` và khóa cột Quyết nghị trên toàn bảng khi độ rộng VN-Index `< 35%` hoặc `Basis VN30F1M <= -8.0`.
- **Hợp nhất Sổ cái `SignalTracker` lên Dashboard & Định cỡ Nhỏ lẻ (`signal_tracker.py`, `position_sizer.py`, `terminal.py`):** Neo cứng `Vùng Mua` vào `entry_original` ngày `T0` qua các chu kỳ quét 30 phút, chặn 100% mã đang `STOPPED_OUT` trong 3 phiên cooldown, khóa `BULL_TRAP_REJECT` theo `MFE`, áp trần Cold-Start `<= 20% NAV` (`0% Margin`) và cảnh báo lô chẵn `100 cp` HOSE.
- **Trung thực hóa Backtest Khóa Sàn (`backtesting/engine.py`, `walk_forward.py`):** Chặn bán thoát ảo tại giá sàn trắng bên mua (`price <= floor_price + 1e-4`), khớp cắt lỗ Gap-Down theo `min(bar.open, stop_loss_price)` và xuất bản trực tiếp thống kê khóa sàn trên **Tab 2** của Web Terminal.



---

## 3. Quản Lý Bộ Nhớ & Tiêu Chuẩn Zero-Waste

- **Zero Memory Leak:** Toàn bộ các cấu trúc dữ liệu chuỗi thời gian đều được ép kiểu `float32` hoặc `int32` trong Pandas/NumPy, tránh phát sinh overhead bộ nhớ.
- **Tự động dọn dẹp Cache:** Các tệp cache dữ liệu tạm thời trong `data/` được giới hạn kích thước và tự động dọn sạch sau khi hoàn tất pipeline kiểm thử.
- **Tổng dung lượng toàn bộ repository:** Đảm bảo duy trì dưới mức **~2.06MB** (vượt xa tiêu chuẩn tối đa 15MB), bảo vệ tối đa dung lượng ổ cứng của người dùng.


## Cập nhật ADR-019: Sổ Cái Tín Hiệu ML v2 & Cổng Mua Mới

- **`signal_tracker.py`:** thêm `count_vn_trading_days()`, `ActiveSignal` v2 (`signal_id`, `schema_version`, `trading_days`, vector T0 mở rộng, `is_closed`, `is_ml_ready`), khóa trạng thái đóng, archive `data/signal_history_ml.jsonl` (rolling 2,000), `update_signals(live_prices, macro_pause_buying)`.
- **`fialda_scanner.py`:** cổng gãy nền (-2.0 ATR POC / VAL), cổng EPS TTM và CAMEL, chuẩn hóa vùng mua, lấy giá live cho mã rớt Top 20 từ `stock_infos` (không thêm HTTP) rồi mới gọi VPS batch.
- **`market_breadth.py` / `trailing_stop.py`:** `DATA_UNAVAILABLE_CAUTION` (40% NAV), ngưỡng `HIGH`/`MODERATE` đồng bộ với `DISTRIBUTION_DANGER`.

```mermaid
flowchart LR
    SCAN[scan_top_rockets] --> GATES[6 New-Buy Gates]
    GATES --> TRK[SignalTracker.update_signals]
    LIVE[live_prices mã rớt Top 20] --> TRK
    TRK --> ACT[(active_signals.jsonl)]
    TRK --> ARC[(signal_history_ml.jsonl)]
    ACT --> CSV[ml_signals_dataset.csv]
    ARC --> CSV
```

## Cập nhật ADR-023: Cơ Chế Duy Trì Vị Thế Khuyến Nghị Trong Ngày (Same-Day Intraday Signal Retention Policy)

- **`fialda_scanner.py` (`retain_same_day_active_signals`, `candidate_from_active_signal`):** Giữ chân các mã cổ phiếu đã phát sinh tín hiệu khuyến nghị mua trong ngày $T_0$ (`first_signal_date[:10] == today`) và vẫn còn hiệu lực (`is_closed == False`, `status != "STOPPED_OUT"`) trên Bảng Khuyến Nghị Tab 1 trong suốt phiên giao dịch, bất kể biến động thứ hạng tức thời. Cập nhật thị giá live và huy hiệu chống FOMO (`⛔ ĐÃ CHẠY > 1.5% — CẤM MUA ĐUỔI`).
- **Chuyển giao $T+1$:** Khi bước sang ngày tiếp theo ($T \ge 1$), mã hoàn thành giai đoạn mở vị thế mới và rời khỏi Tab 1, chuyển giao toàn phần sang Tab 2 (Sổ Cái Vị Thế Đang Nắm Giữ & Theo Dõi Lãi/Lỗ PnL) theo dõi đến hết chu kỳ $T+20$ (TP2 hoặc Stop Loss).

## Cập nhật ADR-024: Kiểm Soát Cắt Lỗ Đáy Chu Kỳ (True Low Stop Loss) & Tất Toán Hết Sóng (Time-Stop Capital Rotation T+7)

- **`signal_tracker.py` (`evaluate_status_and_advice`, `update_signals`):**
  - **True Low Stop Loss:** Kiểm tra vi phạm cắt lỗ theo `effective_low = min(cur_price, low_price, min_price_reached)` thay vì chỉ snapshot giá 30 phút, triệt tiêu 100% thiên kiến sống sót và lãi ảo (như ca VCI rơi 18.05 vi phạm stop 18.58). Chốt `STOPPED_OUT` và `is_closed = True` bất biến.
  - **Trailing Stop Hòa Vốn:** Khi chạm TP1, dời Stop lên `entry_orig`. Kiểm tra hòa vốn theo giá/đáy phiên hiện tại (`current_tick_low < cur_stop`), không nhầm với giá vào $T_0$.
  - **Time-Stop Policy:** Tất toán vị thế sau 7 phiên giao dịch (`trading_days >= 7`) nếu $PnL < +3.0\%$ (`TIME_OUT`, `is_closed = True`), giải phóng sức mua luân chuyển dòng vốn.
- **`terminal.py`:** Phân luồng Tab 2 tinh gọn: Bảng chính chỉ hiển thị 12 vị thế đang nắm giữ; ngăn collapsible lưu trữ lịch sử các vị thế đã chốt TP2, cắt lỗ hoặc tất toán T+7 kèm lý do chi tiết.

## Cập nhật ADR-027: Tự Động Lưu Trữ Vòng Đời Tín Hiệu Đã Đóng & Chuẩn Hóa Logic Hiển Thị Bảng Lịch Sử Vị Thế

- **`signal_tracker.py` (`update_signals`):**
  - Tự động thu gom và lưu trữ vĩnh viễn các vị thế đã đóng (`is_closed == True`) sau khi hết 3 phiên cooldown sang `data/signal_history_ml.jsonl`, giải phóng `data/active_signals.jsonl` luôn ở trạng thái tinh gọn (<15KB).
- **`terminal.py`:**
  - Bổ sung 2 cột thời gian `Ngày Vào T0` và `Ngày Đóng` vào bảng lịch sử vị thế.
  - Sửa đổi miền nghiệp vụ: Giá đóng của vị thế cắt lỗ (`STOPPED_OUT`) bắt buộc là giá kích hoạt Stop Loss thực tế `min(current_price, stop_loss)`, đảm bảo PnL luôn mang dấu âm/hòa vốn, loại bỏ hoàn toàn nghịch lý PnL dương cạnh nhãn Cắt Lỗ.
  - Ngăn chặn hoàn toàn việc hiển thị các bản ghi thử nghiệm cũ (`schema_version == "v1_legacy"`).

## Cập nhật ADR-028: Tab Vị Thế Đã Khuyến Nghị (TP/SL), Hiển Thị Chỉ Số Đánh Giá Tại T0 & Bộ Máy Tự Học Hậu Kiểm (T0 SL vs TP Attribution)

- **`signal_tracker.py` (`evaluate_t0_signal_quality_and_diagnosis`, `analyze_t0_sl_vs_tp_attribution`):**
  - Chẩn đoán tự động chất lượng tín hiệu tại thời điểm khuyến nghị $T_0$, chỉ rõ các chỉ số đạt chuẩn và các chỉ số yếu khiến lệnh chạm SL.
  - Phân tích đối chiếu nhóm `TP` so với nhóm `SL` trên 8 chiều chỉ số định lượng tại $T_0$, xếp hạng mức độ ảnh hưởng (`importance_score`) và sinh quy tắc tối ưu hóa bộ lọc.
- **`terminal.py` (`#hud-tab-t0-audit`, `#t0-attribution-table`, `#t0-recommended-positions-table`):**
  - Bổ sung cột `Chỉ Số Đánh Giá Tại T0` trên cả 2 bảng của Tab 2 và xây dựng bảng AI tự học hậu kiểm SL vs TP.

## Cập nhật ADR-029: Hợp Nhất Tab 2 & Tab 3 Thành Một Bảng Tổng Hợp Duy Nhất (Hybrid Unified Cockpit)

- **`terminal.py` (`#hud-tab-positions`, `#active-positions-table`, `.unified-pos-row`):**
  - Hợp nhất toàn bộ dữ liệu vị thế đang mở và vị thế đã đóng (TP1, TP2, SL, Time-Out T+7) từ Tab 2 và Tab 3 thành một bảng tổng hợp duy nhất 8 cột với thiết kế ô đa tầng tinh gọn (multi-tiered stacked cells).
  - Tích hợp thanh 5 nút lọc tức thì (`filterUnifiedPositions(cat)`): `Tất Cả`, `🟢 Đang Nắm Giữ`, `🎯 Đã Chốt Lời TP`, `🛑 Đã Cắt Lỗ SL`, `⏱️ Tất Toán T+7`.
  - Tích hợp khung phân tích AI Tự Học Hậu Kiểm SL vs TP (`<details id="hud-tab-t0-audit" open>`) ngay dưới bảng tổng hợp, hỗ trợ mở/đóng linh hoạt.
  - Giữ nguyên các class định danh `.live-price`, `.live-pnl`, `.pos-badge` để duy trì 100% khả năng cập nhật giá live qua VPS WebSocket.

## Cập nhật ADR-030: Thiết Kế Bảng Màu Dark Cockpit Chống Chói Mắt & Chuẩn Hóa Typography Giao Diện

- **`terminal.py`:**
  - Chuẩn hóa typography: Mã cổ phiếu màu trắng sáng `#f8fafc` thay thế màu vàng rực `#ffb300`; nhãn thuộc tính chuyển sang màu xám dịu `#64748b`.
  - Bảng màu dịu mắt: Xanh lãi `#34d399` (thay cho xanh neon `#00e676`), Đỏ lỗ `#f87171` (thay cho `#ff5252`), Tham chiếu/Hòa vốn `#94a3b8` (thay cho vàng `#ffb300`).
  - Toàn bộ huy hiệu chuyển sang dạng nền mờ `rgba(R,G,B,0.12)` viền mỏng cùng tông màu.
  - Chuyển đổi thanh điều hướng và nút lọc danh mục sang thiết kế Dark Pill Slate `#1e293b` viền cyan nhẹ.
- **`signal_tracker.py`:**
  - Khử nhiễu cảnh báo: Bỏ cảnh báo "Xung lực T0 yếu" với các mã mang giá trị mặc định `IBD 50 / RS 50`, giúp bảng dữ liệu trang nhã và chuẩn xác.

## Cập nhật ADR-031: Cố Định Khung Cột Freeze Panes, Bảng Đơn Sắc Monochromatic & Tách Bạch 19 Cột Chỉ Số Riêng Biệt (Tab 2)

- **`terminal.py`:**
  - **Khung cuộn Freeze Panes 2 chiều (`.table-container-sticky`, `.unified-positions-table`):**
    - Cố định tiêu đề `thead th` (`position: sticky; top: 0; z-index: 20; background: #0b111e;`).
    - Cố định toàn bộ 9 cột từ STT đến Chốt Lời TP (`col-sticky-1` đến `col-sticky-9`, `left: 0` đến `left: 725px`, `z-index: 15;` kèm shadow ngăn cách tại cột TP), giúp cuộn ngang các chỉ số phía sau mà không bị che khuất bất kỳ thông tin vị thế cốt lõi nào.
    - Cố định các ô góc trên trái `z-index: 35` không bị đè khi cuộn chéo.
    - Đồng bộ hiệu ứng hover trên cả 9 ô sticky và các ô cuộn (`#131c2e !important;`).
  - **Bảng đơn sắc Monochromatic (`#0b111e`):**
    - Loại bỏ hoàn toàn vằn ngựa vằn zebra striping, thống nhất một màu nền tối sâu `#0b111e` trên toàn bộ bảng.
  - **Tách bạch 19 cột chỉ số độc lập:**
    - Phân tách rõ ràng trạng thái và chu kỳ, đồng thời bóc tách mọi chỉ số: `STT`, `Mã CP`, `Trạng Thái`, `Chu Kỳ (Ngày Vào T0 • Ngày Đóng)`, `Giá Vốn`, `Giá Thoát/Live`, `Lãi/Lỗ PnL %`, `Cắt Lỗ (SL)`, `Chốt Lời (TP)`, `Điểm AI`, `Điểm IBD`, `RS 1M`, `Tích Lũy`, `Chu Kỳ RRG`, `Khối Ngoại`, `Tự Doanh`, `Nền POC (ATR)`, `Thanh Khoản`, `AI Chẩn Đoán & Quyết Nghị`.

## Cập nhật ADR-032: Cổng Thanh Toán T+2.5, Nhãn Thắng TP1 & Cập Nhật Sổ Cái Khi TOP 0

- **`signal_tracker.py`:**
  - Hàm `is_t25_settled(trading_days, now_dt)`: hàng khả dụng khi `trading_days >= 3` hoặc `trading_days == 2` và từ 13:00.
  - `evaluate_status_and_advice(..., t25_settled)`: khi chưa về hàng thì không trả `STOPPED_OUT`/`TP2_REACHED` (chỉ cảnh báo, giữ vị thế mở).
  - Trường `ActiveSignal.min_price_since_settled`: đáy kể từ khi hàng về; thay `min_price_reached` trong True-Low Stop Loss (ADR-024). Phiên T+2 chỉ dùng thị giá hiện tại.
  - `target_win_binary` / `WIN_TP1` dựa trên `max_price_reached >= tp1` (thay ngưỡng MFE +5.0% của ADR-019).
- **`fialda_scanner.py` (`scan_top_rockets`):** Khối cập nhật sổ cái tách khỏi điều kiện `top_final`, chạy ở mọi phiên quét có `record_history`; `live_lows` chỉ lấy `lowPrice` phiên hiện tại.

## Cập nhật ADR-033: Dữ Liệu Trung Thực, Giá Thoát Lệnh, Công Thức F-3..F-10 & Cổng Giờ Quét

- **`fialda_scanner.py`:** `_is_dummy_test_token()` giới hạn dữ liệu mẫu cho bộ test; `scan_window_status()` + cờ `--force`; `_drop_unclosed_today_bar()` (F-5); `classify_dual_flow` thêm `TRUNG_TINH` (F-6); chấm điểm bỏ qua rating thiếu (F-7); P/E tự tính; `last_reject_reasons` thống kê lý do loại mã.
- **`volume_profile.py`:** `compute_volume_profile_from_bars()` trải KL trên dải [Low, High] (F-4); lõi tính POC/VA/HVN/LVN tách thành `_profile_from_bins()`.
- **`signal_tracker.py`:** `ActiveSignal.exit_price`, `realized_pnl_pct`; scorecard tách lệnh đã đóng; `is_vn_trading_day()`; badge công khai dùng `trading_days`.
- **`trailing_stop.py`:** Net R:R = `(TP2 − entry − phí) / (R + phí)` (F-3). **`position_sizer.py` / `liquidity_sizer.py`:** bỏ ép 100 cp (F-9), ngưỡng đơn vị duy nhất 1000 (F-10).
- **`vn_market_client.py` / `terminal.py`:** giá chỉ số lỗi = 0.0, Basis hiển thị N/A (`DATA_UNAVAILABLE`); không còn fallback dữ liệu mẫu.
- **Backtest:** `use_mock_fallback=False` mặc định; `WalkForwardCoordinator.data_source`.
- **Workflow:** bỏ trigger `push`, checkout `ref: main`, commit sổ cái trước deploy, không commit `exports/*.html`, CI thêm `compileall`.

## Cập nhật ADR-034: Gia Cố Bảo Mật & Lịch Nghỉ 2027
- **`fialda_scanner.py`:** bỏ log ký tự thông tin đăng nhập; lỗi ghi sổ cái/snapshot được in ra log.
- **`terminal.py` / `quant_search.py`:** `html.escape` nội dung tin tức/sự kiện; snapshot JSON escape `</`; ô tìm kiếm lọc `A-Z0-9`.
- **`cloudflare_worker_cron.js`:** `/scan` yêu cầu `POST` + `Authorization: Bearer <SCAN_TRIGGER_TOKEN>`.
- **`signal_tracker.py`:** `_VN_DATED_HOLIDAYS` (Tết 04–10/02/2027, 03/09/2027) dùng trong `is_vn_trading_day()`.

## Cập nhật ADR-035: Cổng Lọc Vào Lệnh 2 Tầng MUA / WATCHLIST
- **`entry_gates.py` (mới):** `EntryGatePolicy` (`ADAPTIVE_ADR035_POLICY` mặc định, `LEGACY_ADR033_POLICY` để so sánh/quay lui qua `NEIRO_ENTRY_GATE_POLICY`), `GateInput`, `evaluate_entry_gates()` → `GateDecision(tier, reason)`, `format_watchlist_badge()`.
- **`fialda_scanner.py`:** `scan_top_rockets` tính ADTV20 trước rồi gọi `evaluate_entry_gates` một lần cho mỗi mã (thay chuỗi `if … continue` cũ); BUY xếp trước, WATCHLIST lấp chỗ trống đến `top_n` cả khi cầu chì tắt; `FialdaCandidate.watchlist_reason`; `last_reject_details` / `last_watchlist_details`; `format_scan_title()` / `split_buy_and_watchlist_counts()` cho tiêu đề báo cáo; `calculate_portfolio_capacity` dùng ngưỡng ADTV của policy.
- **`ranking_history.py`:** `RankingSnapshot.watchlist`.
- **`terminal.py`:** tiêu đề bảng Top tách số mã MUA / WATCHLIST khi cầu chì tắt.
- **`backtesting/gate_replay.py` (mới):** tải OHLCV thật qua `fetch_real_historical_market_data_2024_2026` (trên RAM), dựng bảng point-in-time (`build_replay_panel`), mô phỏng thoát lệnh T+2.5 trên nến ngày (`simulate_t25_exit`), chấm từng policy (`evaluate_policy`: MUA/phiên, Win TP1, PnL ròng, SL%, MDD Monte Carlo, lợi suất T+3/T+5/T+10).
- **Workflow:** bước quét truyền `NEIRO_ENTRY_GATE_POLICY: ${{ vars.NEIRO_ENTRY_GATE_POLICY }}`.

```mermaid
flowchart LR
    P[Pool Fialda] --> F[Đặc trưng: giá, ADTV20, ATR, POC/VAL, close_pos, EPS, CAMEL, Acc/Dist, dòng tiền]
    F --> G{evaluate_entry_gates}
    G -->|REJECT + lý do| L[last_reject_details / log]
    G -->|BUY| B[Danh sách MUA → enrich → Sổ cái]
    G -->|WATCHLIST + lý do| W[Watchlist: lấp chỗ trống, không ghi sổ cái]
    R[gate_replay: OHLCV Entrade 2024–2026] --> G
```

## Cập nhật ADR-036: Time-Stop Theo Xu Hướng VN-Index
- **`risk_engine/time_stop.py` (mới):** `TimeStopRule(min_sessions, min_gain_pct)`, `TimeStopPolicy(uptrend_rule, downtrend_rule, regime_ma_sessions=50)` (`REGIME_ADR036_POLICY` mặc định, `LEGACY_ADR024_POLICY` qua `NEIRO_TIME_STOP_POLICY=legacy`), `is_market_uptrend(closes, 50)` (thiếu dữ liệu → `None` → luật thận trọng ADR-024).
- **`vn_market_client.py`:** `get_index_daily_closes("VNINDEX", lookback_days)` — chuỗi đóng cửa ngày từ Entrade; lỗi → `[]`.
- **`fialda_scanner.py`:** `get_market_uptrend()` mỗi lần quét (token test → `None`, không gọi mạng), log luật đang dùng, gán `market_uptrend` cho `SignalTracker` của luồng ghi sổ cái và luồng `enrich_candidates_with_trailing_stop_and_history(market_uptrend=…)`.
- **`signal_tracker.py`:** `SignalTracker.time_stop_policy`, `SignalTracker.market_uptrend`; bước 2b của `evaluate_status_and_advice` dùng `policy.rule_for(market_uptrend)`; câu tư vấn TIME_OUT ghi luật và trạng thái thị trường.
- **`gate_replay.py`:** `simulate_t25_exit(time_stop=…, market_uptrend=[…])`, `market_uptrend_series()`, `resimulate_exits()`, `PolicyMetrics.nav_return_pct` / `avg_sessions_held`, CLI `--compare-time-stop`.
- **`walk_forward.py`:** time-stop theo cùng `TimeStopPolicy` với xu hướng VN-Index point-in-time (mã lý do `TIME_STOP_T7` giữ nguyên).
- **Workflow:** bước quét truyền `NEIRO_TIME_STOP_POLICY: ${{ vars.NEIRO_TIME_STOP_POLICY }}`.

```mermaid
flowchart LR
    E[Entrade VNINDEX 1D] --> U{Đóng cửa > MA50?}
    U -->|Có| R1["7 phiên & lãi < 0% → TIME_OUT"]
    U -->|Không / thiếu dữ liệu| R0["7 phiên & lãi < 3% → TIME_OUT (ADR-024)"]
    R1 --> S[SignalTracker.evaluate_status_and_advice]
    R0 --> S
    R1 --> G[gate_replay / walk_forward]
    R0 --> G
```

## Cập nhật ADR-037: Trượt Giá Theo Lệnh Nhỏ Lẻ Thật
- **`risk_engine/liquidity_sizer.py`:** `RETAIL_REFERENCE_NAV_VND = 100tr`, `vn_tick_size_vnd(price, exchange)`, `estimate_retail_slippage_pct(order_shares, adv20_shares, price, exchange)` = nửa bước giá + impact phi tuyến của chính lệnh nhỏ lẻ. `calculate_portfolio_capacity` (lệnh quỹ 10% ADV20) giữ nguyên.
- **`fialda_scanner.py`:** gán `exchange` (HNX theo Top HNX Fialda, mặc định HOSE); bước 5 của `enrich_candidates_with_trailing_stop_and_history` tính `retail_order_shares` từ `calculate_retail_t25_position_size` rồi ghi đè `slippage_est_pct` bằng trượt giá lệnh nhỏ lẻ; báo cáo text/Markdown tách "Sức chứa quỹ (10% ADV20)" và "Trượt giá lệnh nhỏ lẻ (M cp)".
- **`signal_tracker.py`:** chỉ thêm chú thích — `slippage_est_pct_t0` đổi nghĩa từ 07/12/2026, dữ liệu cũ giữ nguyên.

## Cập nhật ADR-038: Mỗi Khung Chỉ Quét Một Lần Dù Nhiều Nguồn Kích Hoạt
- **`fialda_scanner.py`:** `should_run_scan` (cổng giờ ADR-033 → chống trùng), `recent_scan_status` (đọc `data/last_scan.json`, ngưỡng 20 phút), `record_scan_start` (ghi sau khi quét xong, kèm nguồn `NEIRO_SCAN_TRIGGER`).
- **`scanner_and_pages.yml`:** giữ cả nguồn ngoài, schedule và `repository_dispatch` làm dự phòng; truyền `NEIRO_SCAN_TRIGGER`; commit thêm `data/last_scan.json`; `git add` từng file tồn tại (1 đường dẫn thiếu không còn làm hỏng cả lần commit).

## Cập nhật ADR-039: Kỳ Vọng Âm & Công Bố Hiệu Quả Thực Tế
- **`risk_engine/track_record.py` (mới):** `TrackRecord`, `compute_track_record(signals)`, `format_track_record_notice(tr)`; `MIN_CLOSED_TRADES_FOR_PROOF = 100`.
- **`hud/terminal.py`:** gom toàn bộ lệnh đã đóng (kho lưu trữ + sổ cái hiện hành) → dải công bố dưới header; tham số `track_record=` để truyền sẵn; phụ đề header mô tả đúng các yếu tố chấm điểm live.
- **`fialda_scanner.py`:** `format_top_5_markdown(track_record_notice=…)`; `__main__` tính từ `SignalTracker().load_archived_signals()`.
- **`signal_tracker.py`:** `generate_scorecard_markdown` chèn dòng công bố đầu scorecard.
- Luật giao dịch không đổi (nghiên cứu 14 phương án trên OHLCV thật không có phương án nào dương ngoài mẫu).

## Cập nhật ADR-040: Khép Lại Đợt Rà Soát (tách scanner, bỏ HTML khỏi main)
- **`collector/scan_guard.py` (mới):** `scan_window_status`, `recent_scan_status`, `record_scan_start`, `should_run_scan`, hằng `SCAN_WINDOW_*`, `MIN_SCAN_INTERVAL_MINUTES`, `LAST_SCAN_FILE` (ADR-033/038).
- **`collector/scan_report.py` (mới):** `format_top_5_report`, `format_top_5_markdown`, `format_scan_title`, `split_buy_and_watchlist_counts` (ADR-035/037/039). Chỉ import kiểu `FialdaCandidate`/`FialdaScanner` khi type-check, tránh import vòng.
- **`fialda_scanner.py`:** còn API client `FialdaScanner` + chiến lược chọn mã + `__main__`; re-export tên cũ từ 2 module trên.
- **Git:** `exports/index.html`, `exports/404.html` vào `.gitignore`; GitHub Pages phục vụ từ `gh-pages`.

## Cập nhật ADR-041: Multi-Host Failover & `appId` Cho Fialda VIP API
- **`fialda_scanner.py`:** chuyển `BASE_URL` chính sang `https://fwtapi3.fialda.com` kèm chuỗi `FALLBACK_BASE_URLS` (`fwtapi3` → `fwtapi4` → `v2papi`), bổ sung `_candidate_base_urls()` và gửi `appId` trong payload `login()` để khôi phục xác thực khi `v2papi.fialda.com` timeout. Tự động gắn `self.BASE_URL` theo host đăng nhập thành công, dừng ngay nếu `HTTP 401/403`.

