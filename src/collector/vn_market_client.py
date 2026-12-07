"""Client giao tiếp dữ liệu thị trường chứng khoán Việt Nam (Spot, VN30F1M & Institutional Flow)."""

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def _build_pooled_session(pool_size: int = 8) -> requests.Session:
    """Khởi tạo HTTP Session tái sử dụng kết nối TCP/TLS kèm cơ chế tự động thử lại."""
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=0.25,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
    )
    adapter = HTTPAdapter(
        pool_connections=pool_size,
        pool_maxsize=pool_size,
        max_retries=retry,
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NeiroStockVN/1.0"})
    return session


class VNMarketClient:
    """Client lấy dữ liệu giá cơ sở VN30/VN-Index, phái sinh VN30F1M và dòng tiền định chế."""

    TIMEOUT = (3.05, 5.0)
    _SHARED_SESSION: Optional[requests.Session] = None

    def __init__(self, use_mock: bool = True):
        self.use_mock = use_mock

    @classmethod
    def _get_session(cls) -> requests.Session:
        if cls._SHARED_SESSION is None:
            cls._SHARED_SESSION = _build_pooled_session(pool_size=8)
        return cls._SHARED_SESSION

    @classmethod
    def _fetch_entrade_last_close(cls, symbol: str, endpoint_type: str = "index") -> Optional[float]:
        """Lấy giá khớp mới nhất từ API công khai DNSE Entrade (index / derivative)."""
        now = int(time.time())
        from_ts = now - 7 * 86400
        url = (
            f"https://services.entrade.com.vn/chart-api/v2/ohlcs/{endpoint_type}"
            f"?from={from_ts}&to={now}&symbol={symbol}&resolution=1D"
        )
        try:
            resp = cls._get_session().get(url, timeout=cls.TIMEOUT)
            if resp.status_code == 200:
                closes = resp.json().get("c") or []
                if closes:
                    val = float(closes[-1])
                    if val > 0:
                        return round(val, 2)
        except Exception:
            pass
        return None

    @classmethod
    def get_index_daily_closes(cls, symbol: str = "VNINDEX", lookback_days: int = 120) -> List[float]:
        """Chuỗi giá đóng cửa ngày của chỉ số từ Entrade (cũ -> mới). Lỗi / không có dữ liệu -> [] (không bịa)."""
        now = int(time.time())
        url = (
            "https://services.entrade.com.vn/chart-api/v2/ohlcs/index"
            f"?from={now - max(lookback_days, 10) * 86400}&to={now}&symbol={symbol}&resolution=1D"
        )
        try:
            resp = cls._get_session().get(url, timeout=cls.TIMEOUT)
            if resp.status_code == 200:
                return [float(x) for x in (resp.json().get("c") or []) if x is not None and float(x) > 0]
        except Exception:
            pass
        return []

    @classmethod
    def _fetch_vps_derivative_fallback(cls, symbol: str = "VN30F1M") -> Optional[float]:
        """Dự phòng giá hợp đồng tương lai VN30F1M từ VPS Live Datafeed khi Entrade gián đoạn."""
        url = f"https://bgapidatafeed.vps.com.vn/getliststockdata/{symbol}"
        try:
            resp = cls._get_session().get(url, timeout=cls.TIMEOUT)
            if resp.status_code == 200:
                items = resp.json()
                if isinstance(items, list) and items:
                    item = items[0] or {}
                    val = float(item.get("lastPrice") or item.get("r") or 0.0)
                    if val > 0:
                        return round(val, 2)
        except Exception:
            pass
        return None

    def get_spot_and_derivatives_prices(self) -> Dict[str, float]:
        """Lấy giá giao ngay VN30 Index, VN-Index và hợp đồng tương lai VN30F1M."""
        if self.use_mock:
            return {
                "VN30_INDEX": 1315.50,
                "VN30F1M": 1312.20,
                "VNINDEX": 1285.80,
            }

        # Chỉ gọi đúng 3 endpoint hợp lệ (loại bỏ truy vấn /ohlcs/stock?symbol=VN30F1M luôn trả về HTTP 400)
        tasks = [
            ("VN30", "index"),
            ("VNINDEX", "index"),
            ("VN30F1M", "derivative"),
        ]

        def _worker(item):
            key, ep = item
            return key, self._fetch_entrade_last_close(key, endpoint_type=ep)

        fetched: Dict[str, Optional[float]] = {}
        with ThreadPoolExecutor(max_workers=3) as ex:
            for k, val in ex.map(_worker, tasks):
                fetched[k] = val

        vn30 = fetched.get("VN30")
        vnindex = fetched.get("VNINDEX")
        vn30f1m = fetched.get("VN30F1M") or self._fetch_vps_derivative_fallback("VN30F1M")

        # Không bịa giá: nguồn nào lỗi thì trả 0.0 (= không có dữ liệu). Không gán VN30F1M = VN30
        # vì như vậy Basis luôn bằng 0 và hiển thị "Cân bằng" sai sự thật.
        return {
            "VN30_INDEX": float(vn30 or 0.0),
            "VN30F1M": float(vn30f1m or 0.0),
            "VNINDEX": float(vnindex or 0.0),
        }

    def get_institutional_flow(self) -> Dict[str, float]:
        """Lấy giá trị mua bán ròng của Khối ngoại và Tự doanh toàn thị trường (tỷ VND)."""
        if self.use_mock:
            return {
                "FOREIGN_NET_VALUE_BILLION": 285.5,
                "PROP_NET_VALUE_BILLION": 142.0,
                "TOTAL_MARKET_TURNOVER_BILLION": 18500.0,
            }

        foreign_bil = 0.0
        prop_bil = 0.0
        turnover_bil = 0.0
        try:
            from src.collector.fialda_scanner import FialdaScanner

            scanner = FialdaScanner()
            if scanner.login():
                idx_data = scanner.get_market_breadth()
                if isinstance(idx_data, dict):
                    raw_val = float(idx_data.get("totalValue") or 0.0)
                    turnover_bil = round(raw_val / 1e9, 2) if raw_val > 1e6 else round(raw_val, 2)
                    raw_f_net = idx_data.get("foreignNetValue")
                    if raw_f_net is None:
                        fb = idx_data.get("totalForeignBuyValue") if idx_data.get("totalForeignBuyValue") is not None else idx_data.get("foreignBuyValue")
                        fs = idx_data.get("totalForeignSellValue") if idx_data.get("totalForeignSellValue") is not None else idx_data.get("foreignSellValue")
                        if fb is not None or fs is not None:
                            raw_f_net = float(fb or 0.0) - float(fs or 0.0)
                    if raw_f_net is not None:
                        raw_f_val = float(raw_f_net)
                        foreign_bil = round(raw_f_val / 1e9, 2) if abs(raw_f_val) > 1e6 else round(raw_f_val, 2)
                prop_summary = scanner.get_prop_trading_summary()
                prop_bil = round(float(prop_summary.get("market_net_billion") or 0.0), 2)
        except Exception:
            pass

        return {
            "FOREIGN_NET_VALUE_BILLION": foreign_bil,
            "PROP_NET_VALUE_BILLION": prop_bil,
            "TOTAL_MARKET_TURNOVER_BILLION": turnover_bil,
        }
