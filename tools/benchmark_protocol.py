"""Isolated wall-clock benchmarks; synthetic inputs, no held data, no hidden skips."""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, source_manifest, write_json

TEXT = "Лаборатория изучает свойства материалов. Исследование проводится при температуре двадцать градусов. "
SIZES = (1000, 10000, 50000, 2000000)
SESSION_LIMITS = {1000: .03, 10000: None, 50000: 1., 2000000: 60.}
LIMITS = {1000: 0.025, 10000: None, 50000: 0.8, 2000000: 45.0}


def fixture(size):
    return (TEXT * (size // len(TEXT) + 1))[:size]


def scenarios():
    rows = []
    for backend in ("lexical", "model"):
        for size in SIZES:
            rows.append({"backend": backend, "scenario": f"answer-{size}", "answer_chars": size, "document_chars": min(size, 5000), "limit_seconds": LIMITS[size]})
        rows.append({"backend": backend, "scenario": "document-2000000-short-answer", "answer_chars": 1000, "document_chars": 2000000, "limit_seconds": 45.0})
        rows.append({"backend": backend, "scenario": "document-2000000-answer-2000000", "answer_chars": 2000000, "document_chars": 2000000, "limit_seconds": 45.0})
    return rows


def worker(args):
    from spanver.module import verify

    answer, document = fixture(args.answer_chars), fixture(args.document_chars)
    started = time.perf_counter()
    if args.backend == "model":
        from spanver.model_score import verify_model

        def predict():
            return verify_model(answer, document, args.weights, args.head)
    else:
        def predict():
            return verify(answer, document)
    first = predict()
    cold = time.perf_counter() - started
    measurements = []
    repeats = 1 if max(args.answer_chars, args.document_chars) == 2000000 else 5
    for _ in range(repeats):
        started = time.perf_counter()
        result = predict()
        measurements.append(time.perf_counter() - started)
        assert result["spans"] == first["spans"]
    print(json.dumps({"cold_seconds": cold, "samples_seconds": measurements, "median_seconds": statistics.median(measurements), "max_seconds": max(measurements), "runs": repeats, "spans": len(first["spans"])}, allow_nan=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="out/bench/bench.json")
    parser.add_argument("--weights", default="models/rubert-tiny2")
    parser.add_argument("--head", default=str(ROOT / "spanver/model_head.json"))
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--enforce", action="store_true")
    parser.add_argument("--enforce-tz", action="store_true", help="gate warm 50k, 2M and rate from 50k; retain legacy diagnostics")
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--backend", choices=("lexical", "model"))
    parser.add_argument("--answer-chars", type=int)
    parser.add_argument("--document-chars", type=int)
    args = parser.parse_args(argv)
    if args.worker:
        return worker(args)
    report = {"provenance": provenance(), "source_sha256": source_manifest(), "platform": platform.platform(), "python": platform.python_version(), "cpu_count": os.cpu_count(), "cpu": platform.processor(), "method": "separate process per scenario; cold and warmed timings; all warmed samples must meet target; 10k diagnostic only", "scenarios": []}
    selected = [row for row in scenarios() if args.backend is None or row["backend"] == args.backend]
    report["backend"] = args.backend or "both"
    model_error = None
    if any(row["backend"] == "model" for row in selected):
        # Missing delivery artifacts are an immediate product defect, NOT a
        # performance sample or a timeout. Do not allocate an ML runtime here.
        from spanver.model_features import weights_sha
        from spanver.model_score import load_head
        try:
            head = load_head(args.head)
            if head["weights_sha256"] != weights_sha(args.weights):
                raise ValueError("head/encoder bundle mismatch")
        except (OSError, RuntimeError, ValueError) as error:
            model_error = {"error_type": type(error).__name__, "error": str(error)}
    for row in selected:
        if row["backend"] == "model" and model_error:
            row.update(status="missing_or_incompatible_artifact", passed=False, **model_error)
            report["scenarios"].append(row)
            continue
        command = [sys.executable, __file__, "--worker", "--backend", row["backend"], "--answer-chars", str(row["answer_chars"]), "--document-chars", str(row["document_chars"]), "--weights", args.weights, "--head", args.head]
        started = time.perf_counter()
        try:
            result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=args.timeout)
            row["process_wall_seconds"] = time.perf_counter() - started
            if result.returncode:
                row.update(status="error", passed=False, error=(result.stderr or result.stdout)[-4000:])
            else:
                row.update(json.loads(result.stdout.splitlines()[-1]))
                row.update(status="measured", passed=row["limit_seconds"] is None or row["max_seconds"] <= row["limit_seconds"])
        except subprocess.TimeoutExpired:
            row.update(status="timeout", passed=False, timeout_seconds=args.timeout)
        row["session_limit_seconds"] = SESSION_LIMITS[max(row["answer_chars"], row["document_chars"]) if max(row["answer_chars"], row["document_chars"]) == 2000000 else row["answer_chars"]]
        row["session_passed"] = row["status"] == "measured" and (row["session_limit_seconds"] is None or row["max_seconds"] <= row["session_limit_seconds"])
        report["scenarios"].append(row)
        write_json(args.output, report)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    report["session_all_pass"] = all(row.get("session_passed", False) for row in report["scenarios"])
    report["session_scope"] = "Additional user-session limits; original frozen gates remain unchanged"
    report["all_pass"] = all(row["passed"] for row in report["scenarios"])
    # Session TZ: explicit warm 50k <=1s and 2M <=60s, rate from 50k <=.03s/1k.
    # Keep old per-scenario passed/all_pass and 1k diagnostic untouched.
    tz_rows = [r for r in report["scenarios"] if r["answer_chars"] == 50000 or max(r["answer_chars"], r["document_chars"]) == 2000000]
    report["tz_warm_gate"] = bool(tz_rows) and all(r.get("status") == "measured" and r["max_seconds"] <= (1.0 if r["answer_chars"] == 50000 else 60.0) and (r["answer_chars"] != 50000 or r["max_seconds"] / 50 <= .03) for r in tz_rows)
    report["tz_gate_scope"] = "warm max; explicit 50k <=1s, each 2M <=60s, rate max/50 <=.03s per 1k; 1k diagnostic separately reported"
    write_json(args.output, report)
    return 1 if (args.enforce and not report["all_pass"]) or (args.enforce_tz and not report["tz_warm_gate"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
