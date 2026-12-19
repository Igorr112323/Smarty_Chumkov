import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--enforce", action="store_true")
    parser.add_argument("--aggregate-only", action="store_true", help="publish counters, never case IDs/names/outcomes")
    args = parser.parse_args(argv)
    rows = []
    for path in sorted(Path(args.input).glob("*.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    ids = [row["case"]["id"] for row in rows]
    passed = sum(bool(row["passed"]) for row in rows)
    clean = [row for row in rows if not row["case"]["oracle_spans"]]
    errors = [row for row in rows if row["case"]["oracle_spans"]]
    report = {
        "protocol_version": "1.0.0",
        "provenance": provenance(),
        "oracle_sha256": sha256(ROOT / "tests/fixtures/semantic_acceptance.json"),
        "definition": "clean: no spans; error: every oracle matched one-to-one at IoU>=0.5 and no extra predicted spans",
        "total": len(rows),
        "unique_case_ids": len(set(ids)),
        "passed": passed,
        "clean_passed": sum(bool(row["passed"]) for row in clean),
        "clean_total": len(clean),
        "errors_caught": sum(bool(row["passed"]) for row in errors),
        "error_total": len(errors),
        "all_pass": set(ids) == set(range(1, 33)) and len(rows) == 32 and passed == 32,
        "cases": [{
            "id": row["case"]["id"],
            "name": row["case"]["name"],
            "passed": row["passed"],
            "predicted_spans": len(row["result"]["spans"]),
            "oracle_spans": len(row["case"]["oracle_spans"]),
            "matched": row["matched"],
        } for row in rows],
    }
    if args.aggregate_only:
        report.pop("cases")
        report["publication_scope"] = "aggregate-only post-freeze control; no case-level feedback"
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "cases"}, ensure_ascii=False, indent=2))
    return 1 if args.enforce and not report["all_pass"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
