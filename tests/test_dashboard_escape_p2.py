"""Audit P2 (phần còn lại sau ADR-034): dữ liệu từ API Fialda trong bảng cơ bản và bảng Top phải được escape."""

from pathlib import Path
from unittest.mock import patch

from src.collector.fialda_scanner import FialdaCandidate, FialdaScanner
from src.hud.terminal import generate_terminal_html

EVIL = '<img src=x onerror="alert(1)">'


def _render(tmp_path: Path, fund_rows, candidates):
    scanner = FialdaScanner(username="", password="")
    with patch.object(scanner, "get_fundamental_screener_data", return_value=fund_rows), \
         patch.object(scanner, "get_company_news", return_value=[]), \
         patch.object(scanner, "get_company_events", return_value=[]), \
         patch.object(scanner, "get_income_statement", return_value=[]):
        out = tmp_path / "x.html"
        generate_terminal_html(
            output_path=str(out), fialda_candidates=candidates, top_n=len(candidates), active_signals={},
            scanner=scanner, spot_deriv_override={"VN30_INDEX": 1800.0, "VN30F1M": 1801.0},
        )
    return out.read_text(encoding="utf-8")


def test_fundamental_table_escapes_company_name_sector_symbol_and_fscore(tmp_path: Path):
    row = {
        "symbol": "HPG" + EVIL, "company_name": EVIL, "sector": EVIL, "price": 25.0, "f_score_str": EVIL,
        "f_score": 7, "pe": 10.0, "pb": 1.5, "cfo_ni": 1.2, "is_institutional": True,
    }
    html = _render(tmp_path, [row], [])
    assert EVIL not in html
    assert "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;" in html


def test_top_table_escapes_symbol_in_text_and_attributes(tmp_path: Path):
    c = FialdaCandidate(
        symbol='X"><svg onload=alert(1)>', price=25.0, signal_type="CHO_MUA", entry_low=24.8, entry_high=25.2,
        stop_loss=23.5, target_1m=31.0, rs_1m=80, composite_rating=85, acc_diss_rating="B", rrg_r=101.0,
        rrg_m=101.0, foreign_net_value_billion=1.0, ranking_score=50.0, catalyst="test", tp1=26.8, tp2=28.0,
    )
    html = _render(tmp_path, [], [c])
    assert "<svg onload=alert(1)>" not in html
    assert 'data-sym="X&quot;&gt;&lt;svg onload=alert(1)&gt;"' in html
