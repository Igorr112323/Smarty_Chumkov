"""Тесты аудита волны 71 (research/rule53-452/audit71.py)."""
import importlib.util
import json
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDIT_PATH = ROOT / "research/rule53-452/audit71.py"
COUNTERS = ROOT / "research/rule53-452/outputs/wave71/counters.json"


def load():
    spec = importlib.util.spec_from_file_location("audit71", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = load()


def test_formulas():
    assert audit.f1(136, 124, 77) == Fraction(272, 473)
    assert audit.dec(audit.f1(136, 124, 77)) == "0,575053"
    assert audit.dec(audit.f1(4917, 4079, 2581)) == "0,596217"
    assert audit.dec(audit.fpr(4079, 9259)) == "0,305818"
    assert audit.fpr(124, 0) is None


def test_sums_equal_folds():
    data = json.loads(COUNTERS.read_text(encoding="utf-8"))
    for scheme, policies in data["schemes"].items():
        for name, payload in policies.items():
            acc = {}
            for fold in payload["folds"]:
                for level, counters in fold.items():
                    slot = acc.setdefault(level, {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
                    for key, value in counters.items():
                        slot[key] += value
            assert acc == payload["sum"], f"{scheme}/{name}"


def test_models_are_within_fold_and_deterministic():
    data = json.loads((ROOT / "research/rule53-452/outputs/wave71/result71.json")
                      .read_text(encoding="utf-8"))
    assert data["frozen"]["steps"] == 400 and data["frozen"]["lr"] == 0.5
    assert data["frozen"]["l2"] == 1e-3
    thresholds = {x["t"] for x in data["chosen"] if "t" in x}
    assert thresholds <= set(data["frozen"]["thresholds"])


def test_artifacts_pinned():
    for name, (rel, expected) in audit.ARTIFACTS.items():
        path = ROOT / rel
        assert path.is_file(), name
        assert audit.sha256(path) == expected, name
        assert not rel.startswith("out/") and not rel.startswith("Dataset")


def test_audit_passes_and_report_is_honest():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "audit71.json"
        code = audit.main(["--check-report", "--json-only", "--out", str(out)])
        payload = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and payload["failures"] == []
    assert len(payload["rows"]) == 360
    text = (ROOT / "research/rule53-452/outputs/wave71/REPORT.md").read_text(encoding="utf-8")
    assert "Договор не подтверждён".lower() in text.lower()
    assert "val 150 в волне 71 не измерялась" in text
    for bad in audit.FORBIDDEN:
        assert bad not in text.lower()


def test_report_check_catches_regression():
    text = (ROOT / "research/rule53-452/outputs/wave71/REPORT.md").read_text(encoding="utf-8")
    broken = text.replace("0,575053", "0,585053")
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
