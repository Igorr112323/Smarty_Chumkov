"""Train a fresh encoder COMPONENT on the approved registry, never legacy gold.

This replaces the unsafe legacy --data/--out models trainer. It deliberately
cannot promote weights, train the contract head/calibration or authorize held.
The fixed experiment is specified in docs/encoder_training.md before any fit.
"""
import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver import local_model
from tools.encoder_training import DISALLOWED_CLAIMS, EXPERIMENT, SCOPE, examples, fit, validate
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.training_registry import load_registry

EXPERIMENT_FILES = ("requirements-train-encoder.txt", ".github/workflows/train-encoder.yml", "docs/encoder_training.md")


def experiment_files():
    return {name: sha256(ROOT / name) for name in EXPERIMENT_FILES}


def output_directory(value, *, root):
    path = Path(value)
    for candidate in (path.absolute(), path.resolve()):
        if candidate.is_relative_to(root) and not candidate.is_relative_to(root / "out"):
            raise ValueError("encoder candidate may write only project out/ or an external experiment directory; never bundled runtime/evidence")
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError("encoder output directory/parents must not be symlinks")
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ValueError("fresh encoder output must be a new or empty directory; no reuse/warm start")
    return path


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", help="Approved frozen registry (default: out/data)")
    parser.add_argument("--out", help="Fresh candidate directory (default: out/encoder/fit)")
    parser.add_argument("--reason", default="", help="Experiment purpose; never derived from held")
    args = parser.parse_args(argv)
    root = Path(root).resolve()
    try:
        output = output_directory(args.out or root / "out/encoder/fit", root=root)
        registry_directory = Path(args.registry) if args.registry else root / "out/data"
        if output.resolve().is_relative_to(registry_directory.resolve()) or registry_directory.resolve().is_relative_to(output.resolve()):
            raise ValueError("encoder output must be separate from the input registry")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    report = {
        "scope": SCOPE, "provenance": provenance(), "reason": args.reason, "fit_complete": False,
        **{name: False for name in DISALLOWED_CLAIMS},
    }
    try:
        train, val, registry = load_registry(registry_directory, root=root, with_provenance=True)
        spec = copy.deepcopy(EXPERIMENT)
        report.update(registry)
        report.update(source_sha256=source_manifest(), experiment_files_sha256=experiment_files(), experiment=spec,
                      validation_split="val", validation_used_for_selection=False,
                      training_pairs=len(train), validation_pairs=len(val),
                      training_sources=dict(sorted(Counter(pair.get("source_dataset", "unknown") for pair in train).items())))
        train_rows = examples(train, training=True, spec=spec)
        val_rows = examples(val, training=False, spec=spec)
        torch, model, tokenizer, config, details = fit(train_rows, spec=spec)
        report.update(details)
        report["validation"] = validate(torch, model, tokenizer, val_rows, spec)
        checkpoint = local_model.save(output, model, tokenizer, config, extra={
            "experiment": spec, "training_data_sha256": registry["training_data_sha256"],
            "approved_data_manifest_sha256": registry["approved_data_manifest_sha256"],
            "runtime_promoted": False,
        })
        report.update(fit_complete=True, model_name=local_model.MODEL_NAME, weights_sha256=sha256(checkpoint),
                      weights_bytes=checkpoint.stat().st_size, checkpoint=local_model.LOCAL_FILE)
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    write_json(output / "encoder-training.json", report)
    print(json.dumps({name: report[name] for name in ("scope", "fit_complete", "weights_sha256", "error") if name in report}, ensure_ascii=False, indent=2))
    return 0 if report["fit_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
