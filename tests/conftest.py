"""Cấu hình chung cho test (audit P3): code production không còn rẽ nhánh theo `PYTEST_CURRENT_TEST`.

1. Mọi file sổ cái / lịch sử mặc định (`data/*.jsonl`, scorecard, ML CSV) được trỏ sang thư mục tạm
   của từng test, nên test không bao giờ ghi đè dữ liệu production trong `data/`.
2. Hai API gộp của Fialda (Tự doanh GetTuDoanhV2, rating GetExpertAZ) trả `{}` mặc định để test không gọi mạng.
   Test cần dữ liệu cụ thể vẫn `patch.object(scanner, ...)` trên instance như trước (instance thắng class).
"""

import pytest

from src.collector.fialda_scanner import FialdaScanner
from src.collector.ranking_history import RankingHistoryTracker
from src.risk_engine.signal_tracker import SignalTracker


@pytest.fixture(autouse=True)
def _isolate_production_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "_default_data"
    monkeypatch.setattr(SignalTracker, "DEFAULT_FILE", data_dir / "active_signals.jsonl")
    monkeypatch.setattr(SignalTracker, "DEFAULT_ARCHIVE_FILE", data_dir / "signal_history_ml.jsonl")
    monkeypatch.setattr(SignalTracker, "DEFAULT_SCORECARD", data_dir / "advisory_scorecard.md")
    monkeypatch.setattr(SignalTracker, "DEFAULT_ML_DATASET", data_dir / "ml_signals_dataset.csv")
    monkeypatch.setattr(RankingHistoryTracker, "DEFAULT_PATH", data_dir / "ranking_history.jsonl")
    yield data_dir


@pytest.fixture(autouse=True)
def _no_network_bulk_fialda_calls(monkeypatch):
    monkeypatch.setattr(FialdaScanner, "get_prop_trading_map", lambda self: {})
    monkeypatch.setattr(FialdaScanner, "get_expert_az_ratings", lambda self: {})
