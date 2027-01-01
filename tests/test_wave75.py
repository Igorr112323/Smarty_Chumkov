"""Тесты аудита волн 72–75 (research/rule53-452/audit75.py)."""
import importlib.util
import json
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDIT_PATH = ROOT / "research/rule53-452/audit75.py"
OUT = ROOT / "research/rule53-452/outputs"


def load():
    spec = importlib.util.spec_from_file_location("audit75", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = load()


def test_formulas():
    assert audit.f1(5153, 4638, 2345) == Fraction(10306, 17289)
    assert audit.dec(audit.f1(5153, 4638, 2345)) == "0,596102"
    assert audit.dec(audit.fpr(4638, 8700)) == "0,347728"
    assert audit.fpr(124, 0) is None
    assert audit.f1(136, 124, 77) == Fraction(272, 473)
    assert audit.dec(audit.f1(538, 100, 45)) == "0,881245"


def test_sums_equal_folds_every_wave():
    for wave in audit.WAVES:
        data = json.loads((OUT / f"wave{wave}/result{wave}.json").read_text(encoding="utf-8"))
        for scheme, variants in data["schemes"].items():
            for name, payload in variants.items():
                acc = {}
                for fold in payload["folds"]:
                    for level, counters in fold.items():
                        slot = acc.setdefault(level, {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
                        for key, value in counters.items():
                            slot[key] += value
                assert acc == payload["sum"], f"в{wave} {scheme}/{name}"
                assert len(payload["folds"]) == 5, f"в{wave} {scheme}/{name}"


def test_plans_frozen_before_measurement():
    assert json.loads((OUT / "wave75/result75.json").read_text(encoding="utf-8"))["frozen"][
        "q_grid"] == [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
    for wave in ("73", "74"):
        data = json.loads((OUT / f"wave{wave}/result{wave}.json").read_text(encoding="utf-8"))
        assert data["provenance"]["plan"] == f"research/rule53-452/work/w{wave}/plan.md"
    data74 = json.loads((OUT / "wave74/result74.json").read_text(encoding="utf-8"))
    assert set(data74["schemes"]["v7"]) == {"base", "M1", "M2"}


def test_artifacts_pinned():
    for name, (rel, expected) in audit.ARTIFACTS.items():
        path = ROOT / rel
        assert path.is_file(), name
        assert audit.sha256(path) == expected, name
        assert not rel.startswith("out/") and not rel.startswith("Dataset")


def test_audit_passes_and_report_is_honest():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "audit75.json"
        code = audit.main(["--check-report", "--json-only", "--out", str(out)])
        payload = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and payload["failures"] == []
    assert len(payload["rows"]) == 936
    assert payload["variants_without_fold_failures"] == {w: [] for w in audit.WAVES}
    text = (OUT / "wave75/REPORT.md").read_text(encoding="utf-8")
    assert "Контракт **не подтверждён**" in text
    assert "не достигнута ни одним вариантом" in text
    for bad in audit.FORBIDDEN:
        assert bad not in text.lower()


def test_fold_failures_match_recompute():
    saved = json.loads((OUT / "wave75/fold_failures.json").read_text(encoding="utf-8"))
    for wave in audit.WAVES:
        data = json.loads((OUT / f"wave{wave}/result{wave}.json").read_text(encoding="utf-8"))
        _, failures, recomputed = audit.audit_wave(wave, data, saved.get(wave, {}))
        assert failures == [], (wave, failures)
        assert recomputed == saved[wave], wave


def test_report_check_catches_regression():
    text = (OUT / "wave75/REPORT.md").read_text(encoding="utf-8")
    broken = text.replace("0,602972", "0,612972")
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
