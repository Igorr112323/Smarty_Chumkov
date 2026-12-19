"""Verify independent encoder-component fits, never whole-runtime acceptance."""
import argparse
import json
import math
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver import local_model
from spanver.evaluate import confusion
from tools.encoder_training import DISALLOWED_CLAIMS, EXPERIMENT, SCOPE, examples, object_sha, state_sha, validate
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.train_local_model import experiment_files
from tools.training_registry import load_registry


def verify(first, second, *, expected):
    """Pure report checks; actual digests/validation must be set by the caller."""
    errors = []
    identity = expected["provenance"]
    prefix = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"
    run_id, source_sha = identity.get("run_id"), identity.get("sha")
    if (not isinstance(run_id, str) or not run_id.isdigit()
            or identity.get("run_url") != prefix + run_id
            or not isinstance(source_sha, str) or len(source_sha) != 40
            or any(char not in "0123456789abcdef" for char in source_sha)
            or identity.get("event") != "workflow_dispatch"):
        errors.append("encoder verification requires an identified project manual CI run")
    for name, report in (("first", first), ("second", second)):
        def reject(message):
            errors.append(f"{name}: {message}")
        if report.get("fit_complete") is not True or any(report.get(flag) is not False for flag in DISALLOWED_CLAIMS):
            reject("missing candidate-only successful fit / prohibited runtime claim")
        source = report.get("provenance", {})
        if any(source.get(key) != identity.get(key) for key in ("run_id", "run_url", "sha", "event")):
            reject("training run identity mismatch")
        for key in ("training_data_sha256", "approved_data_manifest_sha256", "data_version", "source_sha256",
                    "experiment_files_sha256", "experiment", "training_pairs", "validation_pairs", "train_examples_sha256",
                    "initial_state_sha256", "tokenizer_sha256", "config", "train_candidates", "positive_train_candidates", "negative_train_candidates"):
            if report.get(key) != expected.get(key):
                reject(f"{key} differs from the approved data/code/fresh initialization")
        if (report.get("training_split") != "train" or report.get("validation_split") != "val"
                or report.get("protected_data_used_for_selection") is not False
                or report.get("validation_used_for_selection") is not False):
            reject("training/validation isolation not attested")
        if (not report.get("weights_sha256") or report["weights_sha256"] != report.get("actual_weights_sha256")
                or not report.get("state_sha256") or report["state_sha256"] != report.get("actual_state_sha256")
                or report.get("state_sha256") == report.get("initial_state_sha256")):
            reject("actual serialized weights/tensor digest or fresh-fit update mismatch")
        validation = report.get("validation", {})
        if validation != report.get("actual_validation") or validation.get("examples_sha256") != expected["val_examples_sha256"]:
            reject("saved-checkpoint val recomputation mismatch")
        matrix = validation.get("candidate_confusion", {})
        counts = [matrix.get(key) for key in ("tp", "fp", "fn", "tn")]
        if any(type(count) is not int or count < 0 for count in counts):
            reject("missing raw candidate TP/FP/FN/TN")
        elif (matrix != confusion(*counts) or sum(counts) != expected["val_candidates"]
              or validation.get("candidates") != expected["val_candidates"]):
            reject("candidate metrics/formulas/counts mismatch")
        loss = validation.get("mean_cross_entropy")
        if type(loss) not in (int, float) or not math.isfinite(loss) or loss < 0:
            reject("invalid raw validation loss")
        history = report.get("epoch_mean_batch_loss")
        if (not isinstance(history, list) or len(history) != expected["experiment"]["epochs"]
                or any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in history)):
            reject("missing finite training loss for every fixed epoch")
        if not report.get("versions") or report.get("model_name") != local_model.MODEL_NAME:
            reject("actual versions/model identity missing")
    comparable = ("weights_sha256", "state_sha256", "initial_state_sha256", "validation", "versions", "experiment",
                  "class_weights", "training_sources", "epoch_mean_batch_loss", "reason", "parameters", "tokenizer_sha256")
    if any(first.get(key) != second.get(key) for key in comparable):
        errors.append("independent encoder fits produced different weights, tensors, versions, config or raw validation")
    return errors


def _regular(path):
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents) or not path.is_file():
        raise ValueError("encoder verification requires regular non-symlink output files")
    return path


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", required=True)
    parser.add_argument("--second", required=True)
    parser.add_argument("--registry", help="Approved registry (default: out/data)")
    parser.add_argument("--output", default="out/encoder/encoder-training-verification.json")
    args = parser.parse_args(argv)
    root = Path(root).resolve()
    output = Path(args.output)
    for candidate in (output.absolute(), output.resolve()):
        if candidate.is_relative_to(root) and not candidate.is_relative_to(root / "out"):
            parser.error("encoder verifier may write only project out/ or an external JSON report, never runtime/evidence")
    if output.suffix != ".json" or output.is_symlink() or any(parent.is_symlink() for parent in output.parents):
        parser.error("encoder verification output must be a non-symlink JSON report")
    if any(output.resolve().is_relative_to(Path(directory).resolve()) for directory in (args.first, args.second)):
        parser.error("encoder verification report must be separate from both fit directories")
    identity = provenance()
    report = {"scope": SCOPE, "provenance": identity, "all_pass": False,
              **{name: False for name in DISALLOWED_CLAIMS}}
    try:
        if Path(args.first).resolve() == Path(args.second).resolve():
            raise ValueError("independent fits require separate output directories")
        train, val, registry = load_registry(args.registry, root=root, with_provenance=True)
        train_rows = examples(train, training=True, spec=EXPERIMENT)
        val_rows = examples(val, training=False, spec=EXPERIMENT)
        torch, initial, tokenizer, config = local_model.create(config=EXPERIMENT["config"], seed=EXPERIMENT["seed"])
        torch.set_num_threads(EXPERIMENT["threads"])
        expected = {
            "provenance": identity, "source_sha256": source_manifest(), "experiment_files_sha256": experiment_files(),
            "training_data_sha256": registry["training_data_sha256"], "data_version": registry["data_version"],
            "approved_data_manifest_sha256": registry["approved_data_manifest_sha256"], "experiment": EXPERIMENT,
            "training_pairs": len(train), "validation_pairs": len(val), "train_examples_sha256": object_sha(train_rows),
            "val_examples_sha256": object_sha(val_rows), "val_candidates": len(val_rows),
            "initial_state_sha256": state_sha(initial), "tokenizer_sha256": object_sha(tokenizer.vocab), "config": config,
            "train_candidates": len(train_rows), "positive_train_candidates": sum(row["label"] for row in train_rows),
            "negative_train_candidates": sum(not row["label"] for row in train_rows),
        }
        fits, report_shas, first_files = [], {}, []
        for name in ("first", "second"):
            directory = Path(getattr(args, name))
            training = _regular(directory / "encoder-training.json")
            checkpoint = _regular(directory / local_model.LOCAL_FILE)
            if name == "first":
                first_files = [training, checkpoint]
            elif any(path.samefile(previous) for path, previous in zip((training, checkpoint), first_files)):
                raise ValueError("independent encoder fits cannot share hard-linked output files")
            fit_report = json.loads(training.read_text(encoding="utf-8"))
            if not isinstance(fit_report, dict):
                raise ValueError("encoder training report must be a JSON object")
            torch, model, actual_tokenizer, actual_config, actual_sha = local_model.load(directory)
            torch.set_num_threads(EXPERIMENT["threads"])
            if actual_config != config or actual_tokenizer.vocab != tokenizer.vocab:
                raise ValueError("saved encoder architecture/tokenizer differs from fixed experiment")
            fit_report.update(actual_weights_sha256=actual_sha, actual_state_sha256=state_sha(model),
                              actual_validation=validate(torch, model, actual_tokenizer, val_rows, EXPERIMENT))
            fits.append(fit_report)
            report_shas[name] = sha256(training)
        first, second = fits
        errors = verify(first, second, expected=expected)
        report.update(errors=errors, all_pass=not errors, report_sha256=report_shas,
                      deterministic=first["actual_weights_sha256"] == second["actual_weights_sha256"] and first["actual_state_sha256"] == second["actual_state_sha256"],
                      saved_checkpoint_validation_recomputed=True, source_sha256=expected["source_sha256"])
        for key in ("weights_sha256", "weights_bytes", "state_sha256", "initial_state_sha256", "training_data_sha256",
                    "data_version", "approved_data_manifest_sha256", "experiment", "experiment_files_sha256",
                    "training_pairs", "validation_pairs", "train_candidates", "positive_train_candidates", "negative_train_candidates",
                    "validation", "versions", "config", "tokenizer_sha256", "parameters", "epoch_mean_batch_loss",
                    "protected_data_used_for_selection", "validation_used_for_selection", "initialization", "model_name"):
            if key in first:
                report[key] = first[key]
    except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError, pickle.UnpicklingError, EOFError) as error:
        report["errors"] = [type(error).__name__ + ": " + str(error)]
    write_json(output, report)
    print(json.dumps({key: report[key] for key in ("scope", "all_pass", "deterministic", "weights_sha256", "errors") if key in report}, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
