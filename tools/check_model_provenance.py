"""Fail closed: data decontamination alone never makes an old model clean."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json


def check(data_manifest, model_manifest):
    outputs = data_manifest["outputs"]
    expected_data = {name: outputs[name]["sha256"] for name in ("train.jsonl", "val.jsonl")}
    if model_manifest.get("training_data_sha256") != expected_data:
        raise ValueError("model was not trained/selected on the frozen clean train/val registry")
    if model_manifest.get("protected_data_used_for_selection") is not False:
        raise ValueError("must explicitly attest no protected data used for model/threshold selection")
    files = model_manifest.get("runtime_files_sha256")
    if not isinstance(files, dict) or not files:
        raise ValueError("missing runtime model/config SHA manifest")
    for name, expected in files.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha256(path) != expected:
            raise ValueError(f"model/config provenance mismatch: {name}")
    if not model_manifest.get("training_run_url", "").startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"):
        raise ValueError("missing CI training run URL")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-manifest", required=True)
    parser.add_argument("--model-manifest", default="data/runtime_provenance.json")
    parser.add_argument("--output", default="out/metrics/model-provenance.json")
    args = parser.parse_args(argv)
    report = {"provenance": provenance(), "all_pass": False}
    try:
        data = json.loads(Path(args.data_manifest).read_text(encoding="utf-8"))
        model = json.loads(Path(args.model_manifest).read_text(encoding="utf-8"))
        check(data, model)
        report["all_pass"] = True
    except (OSError, ValueError, KeyError) as error:
        report["error"] = str(error)
        report["next_action"] = "Retrain on clean train/val and publish honest runtime_provenance.json; do not run held with legacy weights."
    write_json(args.output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
