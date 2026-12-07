"""Audit P3: mỗi ADR phải có định danh duy nhất (từng có 2 file cùng số ADR-016)."""

import re
from collections import Counter
from pathlib import Path

DECISIONS = Path(__file__).resolve().parent.parent / "docs" / "decisions"
ADR_FILE = re.compile(r"^(ADR-\d{3}[A-Z]?)-.+\.md$")


def test_adr_ids_are_unique_and_match_their_title():
    ids = []
    for p in sorted(DECISIONS.glob("ADR-*.md")):
        m = ADR_FILE.match(p.name)
        assert m, f"Tên file ADR sai quy ước: {p.name}"
        adr_id = m.group(1)
        ids.append(adr_id)
        first_line = p.read_text(encoding="utf-8").splitlines()[0]
        assert first_line.startswith(f"# {adr_id}:"), f"{p.name}: tiêu đề phải bắt đầu bằng '# {adr_id}:'"
    dup = [k for k, n in Counter(ids).items() if n > 1]
    assert dup == []
