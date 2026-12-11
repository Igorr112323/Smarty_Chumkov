"""Future TRAIN-only gold551 reader, inert until a separate sealed input scope.

There is intentionally NO corpus CLI/dispatcher in this engineering change.
Authored tests may exercise tiny temporary byte packets; current registration
cannot authorize this loader. Never calls training_registry.load_registry,
legacy numerical mains, source rebuilds, VAL/held loaders or a model.
"""
import hashlib
import os
from pathlib import Path
import stat
import uuid

from spanver.v7_inputs import decode_gold, nested_graph, opaque_isolation, strict_json
from tools import protocol_common as protocol
from tools.auto_v6_evidence import gh, regular
from tools.v7_prepare_synthetic import research_barrier

ROOT = Path(__file__).resolve().parent.parent
BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
# Deliberately absent. Infrastructure fixtures are NOT this admission plan.
ADMISSION_PLAN = "data/v7_train_input_admission_plan.json"
ADMISSION_WORKFLOW = ".github/workflows/v7-train-input-admission.yml"
SOURCE_DIRECTORY = "out/v7-train-input-source"
JOURNAL = "out/v7-train-input-admission/gold-access.jsonl"
GOLD_CONTRACT = {"sha256": "346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9",
                 "bytes": 3215123, "pairs": 551, "spans": 213,
                 "reference_sha256": "3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8"}
GOLD_SOURCE = {"run_id": 47636261727, "head_sha": "9f9bf647c0a74290b06246b9034d86f071cab37d",
               "artifact_id": 15981936605, "artifact_name": "v6-QC-original-canonical-TRAIN-plaintext",
               "artifact_digest": "sha256:0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640",
               "size_in_bytes": 4175718, "workflow": ".github/workflows/v6-qc-plaintext.yml"}
INPUT_PINS = ("tools/v7_train_inputs.py", "spanver/v7_inputs.py", "tools/protocol_common.py",
              "tools/data_quality.py", "tools/auto_v6_evidence.py", "tools/v7_prepare_synthetic.py",
              "data/protected_fingerprints.json", "data/v6_qc_plaintext_rebuild_receipt.json",
              "data/v7_data_preparation_plan.json", "docs/research/v7-deep-learning.md")


def read(path):
    return strict_json(regular(path).read_bytes())


def approved_read_scope(*, root=ROOT, api=gh):
    """No caller-supplied boolean or arbitrary --registry can grant access.

    A future plan must separately pin this code, the research completion and
    exact manual CI identity. This grants at most a no-fit TRAIN preflight,
    never curriculum/OOF/calibration. It is absent and blocked today.
    """
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE") != "1"
            or os.environ.get("SPANVER_V7_TRAIN_INPUT_STAGE") != "gold-preflight"):
        raise ValueError("separately registered first-attempt CI TRAIN preflight required before any payload read")
    root = Path(root)
    if not (root / ADMISSION_PLAN).is_file():
        raise ValueError("no sealed V7 TRAIN-input admission plan; engineering fixtures grant no gold access")
    p = read(root / ADMISSION_PLAN)
    if (p.get("schema") != "v7-train-input-admission-plan-v1" or p.get("registration") != "v7-train-input-admission-001"
            or p.get("gold_read_authorized") is not True or p.get("gold_source") != GOLD_SOURCE
            or p.get("gold_contract") != GOLD_CONTRACT or p.get("workflow") != ADMISSION_WORKFLOW
            or any(p.get(k) is not False for k in ("training_authorized", "OOF_authorized", "calibration_authorized",
                "VAL_authorized", "held_authorized", "release_authorized", "runtime_promotion_authorized", "repeat_authorized"))
            or os.environ.get("SPANVER_V7_TRAIN_INPUT_PLAN_SHA256") != protocol.sha256(regular(root / ADMISSION_PLAN))):
        raise ValueError("exact separate no-fit source-bound gold-read scope required")
    pins = p.get("files_sha256")
    if not isinstance(pins, dict) or set(pins) != (set(INPUT_PINS) | {ADMISSION_WORKFLOW}):
        raise ValueError("complete code/fingerprint/original-source admission pins required")
    for name, expected in pins.items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or protocol.sha256(regular(root / rel)) != expected:
            raise ValueError("TRAIN preflight code/metadata pin differs")
    if p.get("research_completion_sha256") != protocol.sha256(regular(root / "data/v7_research_completion.json")):
        raise ValueError("separately pinned actual research completion required")
    research_barrier({}, root=root)
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = api("actions/workflows/" + Path(ADMISSION_WORKFLOW).name + "/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH
           and r["display_title"] == "V7 TRAIN inputs / gold-preflight / " + p["registration"]]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != ADMISSION_WORKFLOW or current["head_branch"] != BRANCH
            or current["head_sha"] != os.environ["GITHUB_SHA"] or current["run_attempt"] != 1
            or current["event"] != "workflow_dispatch" or current["repository"]["full_name"] != REPOSITORY
            or (root / "data/v7_train_input_admission_receipt.json").exists()):
        raise ValueError("one exact source-bound TRAIN preflight, not a new corpus/training permission")
    return p


def authenticate_source(*, api=gh):
    """Metadata only; caller must do this BEFORE any future artifact download."""
    s = GOLD_SOURCE
    run = api("actions/runs/" + str(s["run_id"])); artifact = api("actions/artifacts/" + str(s["artifact_id"]))
    if (run["id"] != s["run_id"] or run["head_sha"] != s["head_sha"] or run["head_branch"] != BRANCH
            or run["path"] != s["workflow"] or run["status"] != "completed" or run["conclusion"] != "success"
            or run["run_attempt"] != 1 or run["event"] != "workflow_dispatch"
            or run["repository"]["full_name"] != REPOSITORY
            or artifact["id"] != s["artifact_id"] or artifact["name"] != s["artifact_name"]
            or artifact["digest"] != s["artifact_digest"] or artifact["size_in_bytes"] != s["size_in_bytes"]
            or artifact["expired"] is not False or artifact["workflow_run"]["id"] != s["run_id"]
            or artifact["workflow_run"]["head_sha"] != s["head_sha"]):
        raise ValueError("exact approved canonical TRAIN source/artifact metadata required")
    return {"run_id": run["id"], "head_sha": run["head_sha"], "artifact_id": artifact["id"],
            "artifact_digest": artifact["digest"], "artifact_name": artifact["name"]}


def _read_gold_bytes(path, journal, *, source_pins,
                     reason="V7 separately registered unchanged TRAIN gold551 input preflight only",
                     operation="v7-gold551-read-no-fit"):
    """Reuse durable journal primitives, NOT the legacy broad source_manifest.

    That legacy inventory also hashes shipped learned weight files. Here only
    the separately checked exact source-code/approval pins are recorded; no
    model/other-packet bytes are opened for a supposedly TRAIN-only intent.
    No global SPANVER_LOGGED_DATASETS grant is left for legacy loaders to reuse.
    """
    protocol.require_acceptance(reason)
    path = regular(path)
    common = {"schema": "v7-TRAIN-only-access-v1", **protocol.provenance(), "access_id": uuid.uuid4().hex,
              "reason": reason, "operation": operation, "source_sha256": dict(source_pins),
              "expected_datasets_sha256": {str(path): GOLD_CONTRACT["sha256"]}}
    intent = {**common, "phase": "intent", "datasets": [{"path": str(path)}]}
    protocol._append_access_record(journal, intent)  # Failure here MUST prevent even opening gold.
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != GOLD_CONTRACT["bytes"]:
                raise ValueError("regular exact-size non-hardlinked TRAIN gold required")
            raw = handle.read(GOLD_CONTRACT["bytes"] + 1)
        if len(raw) != GOLD_CONTRACT["bytes"] or hashlib.sha256(raw).hexdigest() != GOLD_CONTRACT["sha256"]:
            raise ValueError("protected TRAIN gold SHA-256 differs from original approved bytes")
        protocol._append_access_record(journal, {**common, "phase": "authorized", "datasets": [{"path": str(path), "sha256": GOLD_CONTRACT["sha256"]}]})
        return raw
    except BaseException as error:
        protocol._append_access_record(journal, {**intent, "phase": "failed", "error_type": type(error).__name__})
        raise


def load_gold551(*, root=ROOT, api=gh):
    """Only one exact file is opened. Sibling packets, VAL and held are untouched.

    This is input preflight only. A curriculum runner needs its OWN future
    numerical plan; it cannot reuse this loader's no-fit access authorization.
    """
    root = Path(root)
    authority = approved_read_scope(root=root, api=api)
    source = authenticate_source(api=api)
    path = regular(root / SOURCE_DIRECTORY / "registry/gold-qc.json")
    if path.stat().st_size != GOLD_CONTRACT["bytes"]:
        raise ValueError("original gold TRAIN bytes required; no alternate registry/rebuild")
    journal = root / JOURNAL
    if any(p.is_symlink() for p in (journal, *journal.parents)) or (journal.exists() and journal.stat().st_nlink != 1):
        raise ValueError("separate regular durable TRAIN access journal required")
    raw = _read_gold_bytes(path, journal, source_pins=authority["files_sha256"])
    rows, qc = decode_gold(raw, GOLD_CONTRACT)
    isolation = opaque_isolation(rows, read(root / "data/protected_fingerprints.json"))
    graph = nested_graph(rows)
    return rows, graph, {"source": source, "gold_contract": dict(GOLD_CONTRACT), "QC": qc,
                         "isolation": isolation, "proposed_nested_DAG_only": True,
                         "VAL_or_held_opened": False, "model_or_fit_performed": False}
