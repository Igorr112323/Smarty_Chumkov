"""V7 registered preparation only: authored fixtures or original synthetic data.

No TRAIN corpus reads, pretrained models, fitting, inference, calibration,
contractual VAL/held, speed run, release or promotion. Bulk generation is manual
CI only, after research completion, and does NOT approve its own semantics.
"""
import argparse
from collections import Counter
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import v7_synthetic as s
from tools.protocol_common import provenance, sha256, write_json

BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOW = ".github/workflows/v7-data-preparation.yml"
PLAN = "data/v7_data_preparation_plan.json"
OUT = "out/v7-preparation"
PARAMETERS = {"seed": 20261203, "training_worlds": 2000, "synthetic_development_worlds": 200,
              "pairs_per_world": 12, "training_pairs": 24000, "synthetic_development_pairs": 2400,
              "review_pairs": 96, "world_partition": "sha256_rank_first_200_synthetic_dev_remainder_train"}


def regular(path):
    path = Path(path)
    if path.is_symlink() or any(p.is_symlink() for p in path.parents) or not path.is_file():
        raise ValueError("regular non-symlink file required")
    return path


def _unique(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def read(path):
    def invalid(value):
        raise ValueError("nonfinite JSON constant")
    return json.loads(regular(path).read_text(encoding="utf-8"), object_pairs_hook=_unique, parse_constant=invalid)


def plan(*, root=ROOT):
    root = Path(root)
    p = read(root / PLAN)
    if (p.get("schema") != "v7-data-preparation-plan-v1" or p.get("registration") != "v7-preparation-001"
            or p.get("generator_version") != s.VERSION or p.get("parameters") != PARAMETERS
            or p.get("arms") != list(s.ARMS) or p.get("domains") != [d["id"] for d in s.DOMAINS]
            or p.get("coordinate_convention") != s.COORDINATES
            or p.get("research_completion_required") is not True
            or p.get("semantic_review_before_training_required") is not True):
        raise ValueError("exact registered V7 preparation authority required")
    denied = ("corpus_input_authorized", "pretrained_models_authorized", "training_authorized", "OOF_authorized",
              "calibration_authorized", "VAL_authorized", "held_authorized", "speed_authorized",
              "runtime_promotion_authorized", "release_authorized", "favorable_retry_authorized")
    if any(p.get(k) is not False for k in denied):
        raise ValueError("preparation cannot authorize models/corpus/VAL/held/numerics/promotion/retries")
    required = {"spanver/v7_synthetic.py", "spanver/v7_token_labels.py", "spanver/v7_token_model.py",
                "tools/v7_prepare_synthetic.py", "tools/v7_evidence.py", "tests/test_v7_synthetic.py",
                "tests/test_v7_token_labels.py", "tests/test_v7_token_model.py", "tests/test_v7_preparation.py",
                WORKFLOW, "docs/protocol/v7-deep-learning.md", "docs/protocol.md", "data/protected_fingerprints.json",
                "tools/data_quality.py", "tools/protocol_common.py", "tools/auto_v6_evidence.py", "tools/stage1_evidence.py",
                "tests/conftest.py", "tests/isolation/unit_data_guard.py", "tests/isolation/sitecustomize.py",
                "requirements-stage1-modern.txt", "requirements-ci.txt", "requirements-train-lexical.txt"}
    if not isinstance(p.get("files_sha256"), dict) or set(p["files_sha256"]) != required:
        raise ValueError("complete fixed preparation source inventory required")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(regular(root / rel)) != expected:
            raise ValueError("V7 preparation source pin differs: " + name)
    return p


def context(stage):
    events = {"push", "workflow_dispatch"} if stage == "fixtures" else {"workflow_dispatch"}
    if (stage not in {"fixtures", "prepare"} or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_EVENT_NAME") not in events or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("SPANVER_V7_PREPARATION_STAGE") != stage or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("first-attempt exact-source V7 preparation CI required; no local/acceptance bypass")


def research_barrier(p, *, root=ROOT):
    root = Path(root)
    path = root / "data/v7_research_completion.json"
    if not path.is_file():
        raise ValueError("V7 substantial research is still in progress; no completion receipt")
    r = read(path)
    if (r.get("schema") != "v7-research-completion-v1" or r.get("status") != "completed"
            or r.get("preparation_plan_sha256") != sha256(root / PLAN)
            or r.get("sources_and_licenses_reviewed") is not True
            or r.get("requested_research_phase_actually_completed") is not True
            or not isinstance(r.get("time_accounting_and_limitations"), str)
            or not r["time_accounting_and_limitations"].strip()
            or not isinstance(r.get("research_report_sha256"), str)
            or r["research_report_sha256"] != sha256(root / "docs/research/v7-deep-learning.md")
            or r.get("training_authorized") is not False):
        raise ValueError("completed source-bound research phase required, not a placeholder or training permission")
    return r


def _gh(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/" + path]))


def unique_dispatch(p, *, root=ROOT, gh=_gh):
    if os.environ.get("SPANVER_V7_PREPARATION_PLAN_SHA256") != sha256(Path(root) / PLAN):
        raise ValueError("manual dispatch must explicitly supply this exact preparation plan SHA")
    current = gh("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = gh("actions/workflows/v7-data-preparation.yml/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH
           and r["display_title"] == "V7 data preparation / prepare / " + p["registration"]]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != WORKFLOW or current["head_sha"] != os.environ["GITHUB_SHA"]
            or current["event"] != "workflow_dispatch" or current["run_attempt"] != 1):
        raise ValueError("one source-bound preparation dispatch; no silent repeat/favorable restart")
    if (Path(root) / "data/v7_synthetic_preparation_receipt.json").exists():
        raise ValueError("completed preparation cannot be reopened")


def install_preparation_io_guard(*, root=ROOT):
    """Accidental Python IO guard; not an OS sandbox or a security boundary."""
    root = Path(root).resolve()
    allowed_out = root / OUT

    def guard(event, args):
        if event != "open" or isinstance(args[0], int):
            return
        try:
            path = Path(os.fsdecode(args[0]))
            candidates = (Path(os.path.abspath(path)), path.resolve())
        except (TypeError, ValueError):
            return
        for path in candidates:
            try:
                rel = path.relative_to(root)
            except ValueError:
                continue
            if not rel.parts:
                continue
            if rel.parts[0] in {"Dataset", "artifacts", "models", "weights", "model_weights"}:
                raise PermissionError("V7 original-data preparation refuses repository corpora and models")
            if rel.parts[0] in {"out", "tmp", ".private"} and not path.is_relative_to(allowed_out):
                raise PermissionError("V7 preparation may only write/read its own newly generated outputs")
            if path.name.lower() in {"val.jsonl", "gold.jsonl"} or ("held" in path.name.lower() and path.suffix == ".jsonl"):
                raise PermissionError("V7 preparation never opens VAL/held")
    sys.addaudithook(guard)


def partition_worlds(p):
    n = p["parameters"]["training_worlds"] + p["parameters"]["synthetic_development_worlds"]
    order = sorted(range(n), key=lambda i: s.digest(["synthetic-development", p["parameters"]["seed"], i]))
    development = set(order[:p["parameters"]["synthetic_development_worlds"]])
    return {i: "synthetic_dev" if i in development else "train" for i in range(n)}


def check_opaque_isolation(rows, fingerprints):
    from tools.data_quality import document_keys
    if not isinstance(fingerprints.get("roles"), dict) or not fingerprints["roles"]:
        raise ValueError("registered opaque protected fingerprints required")
    blocked_ids, blocked_keys = set(), set()
    for role in fingerprints["roles"].values():
        if not isinstance(role.get("pair_ids"), list) or not isinstance(role.get("document_keys"), list):
            raise ValueError("complete opaque protected role required")
        blocked_ids.update(role["pair_ids"])
        blocked_keys.update(role["document_keys"])
    for row in rows:
        if row["pair_id"] in blocked_ids or document_keys(row) & blocked_keys:
            raise ValueError("synthetic input touches an opaque protected ID/document fingerprint")
    return {"protected_pair_id_hits": 0, "protected_document_hits": 0,
            "protected_texts_or_labels_opened": False, "opaque_role_count": len(fingerprints["roles"])}


def _jsonl(path, rows):
    # Only called after all automatic checks; never partial repair/quarantine.
    with Path(path).open("xb") as handle:
        for row in rows:
            handle.write(s.canonical(row) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())


def _journal(path, row):
    with Path(path).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def prepare():
    context("prepare")
    p = plan()
    research_barrier(p)
    unique_dispatch(p)
    install_preparation_io_guard()
    output = ROOT / OUT
    if output.is_symlink() or any(parent.is_symlink() for parent in output.parents):
        raise ValueError("non-symlink fresh output directory required")
    output.mkdir(parents=True, exist_ok=False)
    journal = output / "preparation-access.jsonl"
    common = {"schema": "v7-original-preparation-access-v1", "provenance": provenance(),
              "plan_sha256": sha256(ROOT / PLAN), "scope": "original_synthetic_generation_no_existing_corpus_or_models"}
    _journal(journal, {**common, "phase": "intent_before_generation"})
    rows = []
    for index, split in partition_worlds(p).items():
        rows.extend(s.world_pairs(p["parameters"]["seed"], index, split=split))
    qc = s.validate_collection(rows, expected_worlds=p["parameters"]["training_worlds"] + p["parameters"]["synthetic_development_worlds"])
    expected = {"train": p["parameters"]["training_pairs"], "synthetic_dev": p["parameters"]["synthetic_development_pairs"]}
    if Counter(row["split"] for row in rows) != Counter(expected):
        raise ValueError("registered exact role counts differ; no silent reduction")
    fp = read(ROOT / "data/protected_fingerprints.json")
    isolation = check_opaque_isolation(rows, fp)
    # Independent repository structural checker, not our relational truth helper.
    from tools.data_quality import inspect_strict, split_integrity
    pools = {split: [r for r in rows if r["split"] == split] for split in expected}
    independent = {split: inspect_strict(items) for split, items in pools.items()}
    cross = split_integrity(pools)
    if not all(result["ok"] for result in independent.values()) or not cross["ok"]:
        raise ValueError("repository strict geometry/role isolation failed")
    packet, key = s.sample_packet(pools["train"])
    if len(packet) != p["parameters"]["review_pairs"]:
        raise ValueError("registered blind sample size differs")
    _jsonl(output / "synthetic_train.jsonl", pools["train"])
    _jsonl(output / "synthetic_dev.jsonl", pools["synthetic_dev"])
    _jsonl(output / "semantic-review-blind.jsonl", packet)
    _jsonl(output / "semantic-review-key.jsonl", key)
    write_json(output / "structural-QC.json", {"constructed": qc, "repository": independent, "split_integrity": cross, "opaque_isolation": isolation})
    names = ("synthetic_train.jsonl", "synthetic_dev.jsonl", "semantic-review-blind.jsonl", "semantic-review-key.jsonl", "structural-QC.json")
    manifest = {name: {"sha256": sha256(output / name), "bytes": (output / name).stat().st_size} for name in names}
    report = {"schema": "v7-synthetic-preparation-v1", "provenance": provenance(), "registration": p["registration"],
              "plan_sha256": sha256(ROOT / PLAN), "generator_version": s.VERSION,
              "outputs": manifest, "counts": {"pairs_by_role": dict(expected), "review_pairs": len(packet),
                  "source_worlds": qc["source_worlds"], "spans": qc["spans"], "span_types": qc["span_types"],
                  "claim_support_counts": qc["claim_support_counts"], "dimensions": qc["dimensions"]},
              "source_sha256": copy.deepcopy(p["files_sha256"]), "opaque_isolation": isolation,
              "structural_and_constructed_truth_QC_pass": True, "semantic_review_completed": False,
              "dataset_admitted_for_training": False, "universal_semantic_zero_noise_proven": False,
              "existing_corpora_opened": False, "pretrained_models_opened": False,
              "training_or_model_inference_performed": False, "VAL_or_held_opened": False,
              "runtime_promoted": False, "all_pass": True}
    # all_pass is scoped to preparation mechanics, NEVER semantic admission or
    # model/contract acceptance; the fields above remain explicitly false.
    write_json(output / "preparation.json", report)
    _journal(journal, {**common, "phase": "completed_preparation_NOT_training_admission", "report_sha256": sha256(output / "preparation.json")})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("guard", "prepare"))
    args = parser.parse_args()
    if args.stage == "guard":
        stage = os.environ.get("SPANVER_V7_PREPARATION_STAGE")
        context(stage)
        p = plan()
        if stage == "prepare":
            research_barrier(p)
            unique_dispatch(p)
        print("Source-bound V7 preparation scope only; no corpus/model IO")
    else:
        prepare()


if __name__ == "__main__":
    main()
