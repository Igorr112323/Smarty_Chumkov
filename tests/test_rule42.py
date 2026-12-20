"""Contract tests for the series-42 claim-substantiation veto (tools/rule42.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule42


def test_unsupported_share_counts_content_stems_outside_window():
    document = ("Кошка сидит на окне. Собака бежит по двору. "
                "Птица поёт в саду.")
    # answer repeats the first sentence -> supported (share 0)
    assert rule42.unsupported_share("Кошка сидит на окне.", document) == 0.0
    # answer adds unknown content -> share > 0
    share = rule42.unsupported_share("Кошка сидит на крыше вертолёта.", document)
    assert 0.0 < share <= 1.0


def test_transform_only_vetoes_never_adds():
    document = "Текст про клетки и их строение. Клетки содержат ядро."
    span = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    # supported answer -> flag vetoed
    assert rule42.transform(span, "Клетки содержат ядро.", document) == []
    # unsupported answer -> flag kept unchanged
    kept = rule42.transform(span, "Марсоход обнаружил лёд под кратером.", document)
    assert kept == span
    # no flag -> no spans
    assert rule42.transform([], "Клетки содержат ядро.", document) == []


def test_threshold_is_module_constant_and_in_open_interval():
    assert 0.0 < rule42.WU_THRESHOLD < 1.0
