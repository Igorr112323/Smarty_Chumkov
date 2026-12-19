"""Verify repeat training of a lexical candidate; never certify the whole runtime."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.evaluate import confusion
from tools.protocol_common import provenance, sha256, source_manifest, write_json

SCOPE = "Lexical two-stage candidate retraining only. Does not close M16/M17/M19, prove transformer/encoder retraining, or authorize held inference."


def verify(first, second, frozen, *, expected_source, expected_code, expected_freeze_sha):
    """Compare reports using actual weights digests supplied by the caller."""
    errors = []
    expected_data = {name: frozen["outputs"][name]["sha256"] for name in ("train.jsonl", "val.jsonl")}
    for name, report in (("first", first), ("second", second)):
        if report.get("fit_complete") is not True or report.get("runtime_promoted") is not False:
            errors.append(f"{name}: missing candidate-only successful fit")
        if (report.get("training_data_sha256") != expected_data or report.get("data_version") != frozen.get("version")
                or report.get("approved_data_manifest_sha256") != expected_freeze_sha):
            errors.append(f"{name}: clean registry data SHA/version mismatch")
        if (report.get("protected_data_used_for_selection") is not False
                or report.get("training_split") != "train" or report.get("selection_split") != "val"
                or report.get("selection", {}).get("split") != "val"):
            errors.append(f"{name}: training/selection isolation not attested")
        source = report.get("provenance", {})
        if any(source.get(key) != expected_source.get(key) for key in ("run_id", "sha", "run_url")):
            errors.append(f"{name}: training run identity mismatch")
        if report.get("source_sha256") != expected_code or not expected_code:
            errors.append(f"{name}: code SHA mismatch")
        if report.get("weights_sha256") != report.get("actual_weights_sha256") or not report.get("weights_sha256"):
            errors.append(f"{name}: output weights digest mismatch")
        result = report.get("val", {})
        if (type(report.get("train_pairs")) is not int or report["train_pairs"] <= 0
                or type(report.get("val_pairs")) is not int or report["val_pairs"] <= 0
                or report.get("train_pairs") != frozen["outputs"]["train.jsonl"].get("pairs")
                or report.get("val_pairs") != frozen["outputs"]["val.jsonl"].get("pairs")
                or result.get("n_pairs") != report.get("val_pairs")
                or result.get("protocol_version") != frozen.get("protocol_version")):
            errors.append(f"{name}: protocol or pair counts mismatch")
        for level in ("span_level", "token_level", "pair_existence", "fragment_candidate_level"):
            matrix = result.get(level, {})
            counts = [matrix.get(key) for key in ("tp", "fp", "fn", "tn")]
            if (not {"tp", "fp", "fn", "tn"} <= matrix.keys()
                    or any(type(count) is not int or count < 0 for count in counts[:3])
                    or (level == "span_level" and counts[3] is not None)
                    or (level != "span_level" and (type(counts[3]) is not int or counts[3] < 0))):
                errors.append(f"{name}: {level} missing raw TP/FP/FN/TN")
                continue
            derived = confusion(*counts)
            if any(key not in matrix or matrix[key] != value for key, value in derived.items()):
                errors.append(f"{name}: {level} metrics do not match unrounded raw counts")
        constraint = report.get("selection", {}).get("max_token_fpr")
        measured = result.get("token_level", {}).get("fpr")
        if (not isinstance(constraint, (int, float)) or not isinstance(measured, (int, float))
                or not 0.0 <= measured <= constraint <= 1.0):
            errors.append(f"{name}: val token-FPR constraint was not satisfied")
    if (not expected_source.get("run_id") or not expected_source.get("sha")
            or not expected_source.get("run_url", "").startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/")):
        errors.append("only an identified project CI run may verify a training candidate")
    comparable = ("weights_sha256", "actual_weights_sha256", "versions", "config", "seed", "val", "grid", "train_pairs", "val_pairs", "train_sources", "selection", "initialization", "approved_data_manifest_sha256", "data_freeze_run_url", "reason")
    if any(first.get(key) != second.get(key) for key in comparable):
        errors.append("independent fresh fits produced different weights, config, versions or metrics")
    if not first.get("versions") or first.get("seed") is None:
        errors.append("training versions/seed missing")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--first", required=True, help="First fresh training output directory")
    parser.add_argument("--second", required=True, help="Second fresh training output directory")
    parser.add_argument("--frozen", default="data/frozen_manifest.json")
    parser.add_argument("--output", default="out/training/training-verification.json")
    args = parser.parse_args(argv)
    identity = provenance()
    report = {"scope": SCOPE, "provenance": identity, "all_pass": False,
              "runtime_promoted": False, "complete_runtime_provenance": False, "held_inference_authorized": False}
    try:
        reports, report_shas = [], {}
        for name in ("first", "second"):
            directory = Path(getattr(args, name))
            weights, training = directory / "ranker_weights.json", directory / "training.json"
            if directory.is_symlink() or weights.is_symlink() or training.is_symlink():
                raise ValueError("training outputs must not be symlinks")
            data = json.loads(training.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("training report must be a JSON object")
            payload = json.loads(weights.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or set(payload) != {"cand", "pair", "config"} or payload["config"] != data.get("config"):
                raise ValueError("candidate weights schema/config does not match the report")
            data["actual_weights_sha256"] = sha256(weights)
            reports.append(data)
            report_shas[name] = sha256(training)
        frozen = json.loads(Path(args.frozen).read_text(encoding="utf-8"))
        code = source_manifest()
        errors = verify(*reports, frozen, expected_source=identity, expected_code=code, expected_freeze_sha=sha256(args.frozen))
        if frozen.get("all_pass") is not True:
            errors.append("unapproved frozen data manifest")
        first, second = reports
        report.update(errors=errors, all_pass=not errors,
                      deterministic=first["actual_weights_sha256"] == second["actual_weights_sha256"],
                      report_sha256=report_shas, source_sha256=code)
        for key in ("weights_sha256", "data_version", "approved_data_manifest_sha256", "training_data_sha256", "data_freeze_run_url", "protected_data_used_for_selection", "versions", "seed", "train_pairs", "val_pairs", "train_sources", "candidate_rows", "positive_candidates", "selection", "config", "val", "val_target_status", "grid", "initialization", "question_mode"):
            if key in first:
                report[key] = first[key]
    except (OSError, ValueError, KeyError, TypeError) as error:
        report["errors"] = [type(error).__name__ + ": " + str(error)]
    write_json(args.output, report)
    print(json.dumps({key: report[key] for key in ("scope", "all_pass", "deterministic", "weights_sha256", "errors") if key in report}, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
