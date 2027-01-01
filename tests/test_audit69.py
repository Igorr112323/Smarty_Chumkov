"""Тесты аудита отчёта волны 69 (research/rule53-452/audit69.py).

Проверяют три вещи:
1) формулы F1/FPR и разбор сохранённых агрегатов дают именно те значения, что записаны
   в квитанциях evaluator 1.0.0;
2) сам аудит на текущем дереве проходит без расхождений (42 строки, 6 артефактов,
   8 независимых сверок), то есть ни один артефакт не подменён;
3) проверка отчёта действительно ловит регрессию: подменённое число в копии REPORT.md
   обязано провалить проверку.

Тесты не запускают обучение, не читают корпус и не обращаются к отложенной части — только
те же сохранённые агрегаты, что и сам аудит.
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

AUDIT_PATH = ROOT / "research/rule53-452/audit69.py"


def load_audit():
    spec = importlib.util.spec_from_file_location("audit69", AUDIT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module      # нужен dataclass-ам внутри audit69.py
    spec.loader.exec_module(module)
    return module


audit = load_audit()


def test_f1_formula_uses_double_tp_in_denominator():
    # 107/93/141 → 214/448; именно это значение записано в квитанции release53.
    assert audit.f1_fraction(107, 93, 141) == Fraction(214, 448)
    assert audit.dec(audit.f1_fraction(107, 93, 141)) == "0,477679"
    # Ошибочный знаменатель TP+FP+FN даёт 0,478134 — такого значения в отчёте быть не должно.
    assert audit.dec(Fraction(214, 341)) == "0,627566"
    assert audit.dec(audit.f1_fraction(82, 95, 166)) == "0,385882"
    assert audit.dec(Fraction(164, 343)) == "0,478134"


def test_f1_matches_stored_receipt_values_exactly():
    receipt = json.loads((ROOT / "docs/reports/release53/evidence/rule53_once.json")
                         .read_text(encoding="utf-8"))
    for who in ("rule", "ref48", "baseline"):
        for key in ("cov", "cov1to1", "strict", "tok", "ans"):
            node = receipt["held351"]["summary"][who][key]
            value = audit.f1_fraction(node["tp"], node["fp"], node["fn"])
            assert abs(float(value) - float(node["f1"])) < 1e-12, (who, key)
            if node.get("fpr") is not None:
                fpr = audit.fpr_fraction(node["fp"], node["tn"])
                assert abs(float(fpr) - float(node["fpr"])) < 1e-12, (who, key)


def test_fpr_is_undefined_without_tn():
    assert audit.fpr_fraction(93, None) is None
    assert audit.dec(audit.fpr_fraction(3720, 6185)) == "0,375568"


def test_artifacts_are_pinned_and_verified():
    rows, failures = [], []
    for name, spec in audit.ARTIFACTS.items():
        path = ROOT / spec["path"]
        assert path.is_file(), name
        assert spec["sha256"] is not None, f"{name}: SHA-256 не зафиксирован"
        assert audit.sha256(path) == spec["sha256"], name
    assert not failures and not rows


def test_artifacts_use_only_publishable_paths():
    # Аудит читает только опубликованные агрегаты: без out/, Dataset/ и локальных путей.
    for spec in audit.ARTIFACTS.values():
        path = spec["path"]
        assert not path.startswith("out/")
        assert not path.startswith("Dataset")
        assert ":" not in path and "\\" not in path


def test_rows_all_confirmed_and_cross_checks_identical():
    rows, failures = audit.build_rows()
    assert failures == []
    assert len(rows) == 42
    assert {r["status"] for r in rows} == {"подтверждено"}
    cross, cross_failures = audit.cross_checks(rows)
    assert cross_failures == []
    assert len(cross) == 8
    assert all(c["identical"] for c in cross)


def test_delivery_counters_are_rule53_not_rule48():
    rows, _ = audit.build_rows()
    by_id = {r["id"]: r for r in rows}
    delivery = by_id["held.rule53.cov"]["counters"]
    previous = by_id["held.rule48.cov"]["counters"]
    assert delivery == {"tp": 107, "fp": 93, "fn": 141, "tn": None}
    assert previous == {"tp": 107, "fp": 95, "fn": 141, "tn": None}
    assert by_id["held.rule53.one"]["f1"]["printed"] == "0,387707"
    assert by_id["held.rule48.one"]["f1"]["printed"] == "0,385882"
    assert by_id["held.rule53.strict"]["f1"]["printed"] == "0,274232"
    assert by_id["held.rule48.strict"]["f1"]["printed"] == "0,272941"


def test_report_checks_pass_on_current_report():
    results, failures = audit.check_report(audit.REPORT)
    assert failures == []
    assert len(results) >= 45
    assert all(r["status"] == "ok" for r in results)
    text = audit.REPORT.read_text(encoding="utf-8")
    for bad in audit.FORBIDDEN_ANYWHERE:
        assert bad not in text, bad


def test_report_checks_catch_a_regression():
    text = audit.REPORT.read_text(encoding="utf-8")
    broken = text.replace("0,387707", "0,478134")
    assert broken != text
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "REPORT.md"
        path.write_text(broken, encoding="utf-8")
        _, failures = audit.check_report(path)
    assert any("0,478134" in f for f in failures)


def test_audit_exit_code_is_zero_on_current_tree():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "audit69.json"
        code = audit.main(["--check-report", "--json-only", "--out", str(out)])
        payload = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0
    assert payload["failures"] == []
    assert len(payload["rows"]) == 42
    assert len(payload["unconfirmed"]) == 4


def _run_all():
    """Запуск без pytest: python3 -B -X utf8 tests/test_audit69.py"""
    import traceback
    names = sorted(n for n in globals() if n.startswith("test_") and callable(globals()[n]))
    failed = 0
    for name in names:
        try:
            globals()[name]()
            print(f"  ok   {name}")
        except Exception:
            failed += 1
            print(f"  FAIL {name}")
            traceback.print_exc()
    print(f"{len(names) - failed} из {len(names)} тестов пройдено")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_run_all())
