"""Тесты аудита волны 70 (research/rule53-452/audit70.py).

Проверяют: формулы, равенство суммы фолдов сохранённым суммам, прохождение аудита на текущем дереве,
срабатывание проверки на подменённом числе, наличие зафиксированных планов и отсутствие приватных
путей в артефактах аудита. Ничего не измеряют и не читают корпус.
"""
import importlib.util
import json
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDIT_PATH = ROOT / "research/rule53-452/audit70.py"


def load_audit():
    spec = importlib.util.spec_from_file_location("audit70", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = load_audit()
COUNTERS = ROOT / "research/rule53-452/outputs/wave70/counters.json"


def test_f1_formula_and_delivery_values():
    assert audit.f1(136, 124, 77) == Fraction(272, 473)
    assert audit.dec(audit.f1(136, 124, 77)) == "0,575053"
    assert audit.dec(audit.f1(5153, 4638, 2345)) == "0,596102"
    assert audit.dec(audit.fpr(4638, 8700)) == "0,347728"
    assert audit.dec(audit.f1(145, 102, 50)) == "0,656109"
    # FPR не определён там, где нет TN (покрытие, 1:1, строгий IoU)
    assert audit.fpr(124, 0) is None


def test_sum_of_folds_equals_saved_sum():
    data = json.loads(COUNTERS.read_text(encoding="utf-8"))
    for variant, payload in data["core"]["variants"].items():
        for scheme, block in payload["schemes"].items():
            total = {}
            for fold in block["folds"]:
                for level, counters in fold.items():
                    slot = total.setdefault(level, {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
                    for key, value in counters.items():
                        slot[key] += value
            assert total == block["sum"], f"{variant}/{scheme}"


def test_artifacts_pinned_and_no_private_paths():
    for name, (rel, expected) in audit.ARTIFACTS.items():
        path = ROOT / rel
        assert path.is_file(), name
        assert audit.sha256(path) == expected, f"{name}: SHA не совпал"
        assert not rel.startswith("out/") and not rel.startswith("Dataset")


def test_audit_passes_on_current_tree():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "audit70.json"
        code = audit.main(["--check-report", "--json-only", "--out", str(out)])
        payload = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and payload["failures"] == []
    assert len(payload["rows"]) == 780


def test_report_states_deficit_and_does_not_claim_closure():
    text = (ROOT / "research/rule53-452/outputs/wave70/REPORT.md").read_text(encoding="utf-8")
    for needle in ("0,477679", "0,484765", "нужно FP ≤ 1000 (−81)", "нужно TP 952 (+92)",
                   "0,561404",
                   "договор не подтверждён".capitalize()):
        assert needle in text or needle.lower() in text.lower(), needle
    for bad in audit.FORBIDDEN:
        assert bad not in text.lower()


def test_report_check_catches_regression():
    text = (ROOT / "research/rule53-452/outputs/wave70/REPORT.md").read_text(encoding="utf-8")
    broken = text.replace("0,575053", "0,585053")
    assert broken != text
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "REPORT.md"
        path.write_text(broken, encoding="utf-8")
        _, failures = audit.audit_report(path)
    assert failures


def test_plans_are_frozen_files():
    plan = ROOT / "research/rule53-452/work/w70/plan.md"
    plan2 = ROOT / "research/rule53-452/work/w70/plan2.md"
    assert plan.is_file() and plan2.is_file()
    text = plan.read_text(encoding="utf-8")
    assert "Критерий выбора (зафиксирован до измерения)" in text
    assert "Порядок предпочтения" in text
    assert "0,60" in plan2.read_text(encoding="utf-8")
    plan3 = ROOT / "research/rule53-452/work/w70/plan3.md"
    assert plan3.is_file() and "0,40" in plan3.read_text(encoding="utf-8")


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
