"""Kiểm thử ADR-034: lịch nghỉ Tết 2027, không lộ thông tin đăng nhập, escape nội dung bên thứ ba."""

import io
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.collector.fialda_scanner import FialdaScanner
from src.hud.quant_search import generate_quant_search_cockpit_html
from src.hud.terminal import generate_terminal_html
from src.risk_engine.signal_tracker import count_vn_trading_days, is_vn_trading_day


def test_tet_2027_is_not_counted_as_trading_sessions():
    """Tết Đinh Mùi 04–10/02/2027: từ Thứ Tư 03/02 tới Thứ Năm 11/02 chỉ có 1 phiên (11/02)."""
    assert is_vn_trading_day(date(2027, 2, 3)) is True
    for d in (4, 5, 8, 9, 10):
        assert is_vn_trading_day(date(2027, 2, d)) is False
    assert count_vn_trading_days(date(2027, 2, 3), date(2027, 2, 11)) == 1
    assert is_vn_trading_day(date(2027, 9, 3)) is False


def test_login_never_prints_credential_fragments():
    scanner = FialdaScanner(username="someone@example.com", password="Secr3tPassw0rd!")
    resp = MagicMock(status_code=401, text="Unauthorized")
    buf = io.StringIO()
    with patch.object(scanner.session, "post", return_value=resp), redirect_stdout(buf):
        assert scanner.login() is False
    out = buf.getvalue()
    for fragment in ("someone", "@example.com", "Secr3t", "Passw0rd", "user_len", "pwd_len"):
        assert fragment not in out


def test_third_party_news_is_html_escaped(tmp_path: Path):
    scanner = FialdaScanner(username="", password="")
    evil = '<img src=x onerror="alert(1)">'
    with patch.object(scanner, "get_company_news", return_value=[{
        "symbol": "HPG", "title": evil, "source": "x", "time": "2026-12-07", "short_content": evil + " body",
    }]), patch.object(scanner, "get_company_events", return_value=[{
        "symbol": "HPG", "event_name": evil, "date": "2026-12-10",
    }]), patch.object(scanner, "get_income_statement", return_value=[]):
        out = tmp_path / "x.html"
        generate_terminal_html(
            output_path=str(out), fialda_candidates=[], top_n=0, active_signals={},
            scanner=scanner, spot_deriv_override={"VN30_INDEX": 1800.0, "VN30F1M": 1801.0},
        )
    html = out.read_text(encoding="utf-8")
    assert evil not in html
    assert "&lt;img src=x onerror=" in html


def test_embedded_snapshot_cannot_close_script_tag():
    html = generate_quant_search_cockpit_html({"HPG": {"note": "</script><script>alert(1)</script>"}})
    assert "</script><script>alert(1)" not in html
