"""Тесты аудита волны 76 (research/rule53-452/audit76.py) и сегментации новой базы."""
import importlib.util
import json
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDIT_PATH = ROOT / "research/rule53-452/audit76.py"
OUT = ROOT / "research/rule53-452/outputs/wave76"
W76 = ROOT / "research/rule53-452/work/w76"


def load():
    spec = importlib.util.spec_from_file_location("audit76", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = load()


def test_formulas():
    assert audit.f1(136, 124, 77) == Fraction(272, 473)
    assert audit.dec(audit.f1(136, 124, 77)) == "0,575053"
    assert audit.dec(audit.f1(110, 78, 103)) == "0,548628"
    assert audit.dec(audit.fpr(4638, 8700)) == "0,347728"
    assert audit.fpr(0, 0) is None


def test_sums_equal_folds_every_series():
    for series in audit.SERIES:
        data = json.loads((OUT / f"result{series}.json").read_text(encoding="utf-8"))
        for scheme, variants in data["schemes"].items():
            for name, payload in variants.items():
                acc = {}
                for fold in payload["folds"]:
                    for level, counters in fold.items():
                        slot = acc.setdefault(level, {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
                        for key, value in counters.items():
                            slot[key] += value
                assert acc == payload["sum"], f"76{series} {scheme}/{name}"
                assert len(payload["folds"]) == 5


def test_plans_frozen_before_measurement():
    d76 = json.loads((OUT / "result76.json").read_text(encoding="utf-8"))
    d76b = json.loads((OUT / "result76b.json").read_text(encoding="utf-8"))
    d76c = json.loads((OUT / "result76c.json").read_text(encoding="utf-8"))
    assert d76["provenance"]["plan"] == "research/rule53-452/work/w76/plan.md"
    assert d76b["provenance"]["plan"] == "research/rule53-452/work/w76/plan2.md"
    assert d76c["provenance"]["plan"] == "research/rule53-452/work/w76/plan3.md"
    assert d76c["frozen"]["tau_a"][0] == 0.20 and d76c["frozen"]["tau_c"] == [0.30, 0.40, 0.50, 0.60]
    assert d76["frozen"]["tau_grid"] == d76b["frozen"]["tau_grid"]
    for series in ("76", "76b", "76c"):
        plan = (W76 / {"76": "plan.md", "76b": "plan2.md", "76c": "plan3.md"}[series])
        text = plan.read_text(encoding="utf-8").lower()
        assert "зафиксированный до измерения" in text
        assert audit.sha256(plan).startswith("8a0cdf06" if series == "76" else
                                             "5909a183" if series == "76b" else "21dbe9ef")


def test_clause_segmentation_is_pure_and_inside_answer():
    sys.path.insert(0, str(ROOT / "research/rule53-452/work" / "w76"))
    import runner76 as r76
    text = "Первый вывод, и второй вывод; третий — с числом 42. Второе предложение, которое спорно."
    first = r76.clauses(text)
    assert first == r76.clauses(text)
    assert first
    for start, end in first:
        assert 0 <= start <= end < len(text)
        assert text[start] != " " and text[end] != " "
    assert all(len(t.split()) >= 2 for t in (text[s:e + 1] for s, e in first))
    assert sorted(first) == first


def test_artifacts_pinned():
    for name, (rel, expected) in audit.ARTIFACTS.items():
        path = ROOT / rel
        assert path.is_file(), name
        assert audit.sha256(path) == expected, name
        assert not rel.startswith("out/") and not rel.startswith("Dataset")


def test_audit_passes_and_report_is_honest():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "audit76.json"
        code = audit.main(["--check-report", "--json-only", "--out", str(out)])
        payload = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and payload["failures"] == []
    assert len(payload["rows"]) == 792
    assert payload["variants_without_fold_failures"] == {s: [] for s in audit.SERIES}
    text = (OUT / "REPORT.md").read_text(encoding="utf-8")
    assert "Контракт **не подтверждён**" in text
    assert "не достигнута ни одним вариантом" in text
    assert "не упакована" in text or "не входит" in text
    for bad in audit.FORBIDDEN:
        assert bad not in text.lower()


def test_fold_failures_match_recompute():
    saved = json.loads((OUT / "fold_failures.json").read_text(encoding="utf-8"))
    for series in audit.SERIES:
        data = json.loads((OUT / f"result{series}.json").read_text(encoding="utf-8"))
        _, failures, recomputed = audit.audit_series(series, data, saved.get(series, {}))
        assert failures == [], (series, failures)
        assert recomputed == saved[series], series


def test_report_check_catches_regression():
    text = (OUT / "REPORT.md").read_text(encoding="utf-8")
    broken = text.replace("0,548628", "0,558628")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "REPORT.md"
        path.write_text(broken, encoding="utf-8")
        _, failures = audit.audit_report(path)
    assert failures


def _run_all():
    names = sorted(n for n in globals() if n.startswith("test_") and callable(globals()[n]))
    failed = 0
    for name in names:
        try:
            globals()[name]()
            print(f"  ok   {name}")
        except Exception:
            failed += 1
            print(f"  FAIL {name}")
            import traceback
            traceback.print_exc()
    print(f"{len(names) - failed} из {len(names)} тестов пройдено")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_run_all())
