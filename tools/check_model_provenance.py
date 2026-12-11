"""Complete, fail-closed runtime lineage attestation; never a quality acceptance.

This checker hashes approved PUBLIC metadata and runtime assets only. It does
not load ML models, deserialize checkpoints, read corpora, train, or promote.
See docs/runtime_provenance.md for the trust boundary and missing producers.
"""
import argparse
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import RUN_PREFIX, _object, _regular_file, load_approved_freeze

SCHEMA = "spanver-runtime-provenance-v1"
PROFILE = "spanver-dual-backend-v1"
EVIDENCE_SCHEMA = "spanver-runtime-component-evidence-v1"
# Include ALL shipped learned paths, even the optional question path and the
# embedded base coefficients/calibration. One clean component cannot launder
# the other defaults/fallbacks. A different runtime needs a reviewed profile.
COMPONENT_FILES = {
    "lexical_base": ("spanver/module.py",),
    "lexical_ranker": ("spanver/ranker_weights.json",),
    "question_ranker": ("spanver/ranker_weights_v26.zlib",),
    "model_head": ("artifacts/model_head.json",),
    "share_calibration": ("spanver/module.py",),
}
REQUIRED_COMPONENTS = frozenset((*COMPONENT_FILES, "encoder"))
REQUIRED_CODE = frozenset(f"spanver/{name}.py" for name in (
    "__init__", "module", "ranker", "local_ranker", "tree_model", "model_features", "model_score", "local_model"))
HELD_FILE = "held351_v4.jsonl"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")


def _digest(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def _path(root, name):
    """No traversal, symlink parents, or absolute/Windows/ambiguous paths."""
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("runtime path must be a canonical repository-relative POSIX path")
    parts = PurePosixPath(name)
    if parts.is_absolute() or parts.as_posix() != name or any(part in {".", ".."} for part in parts.parts):
        raise ValueError("runtime path must be a canonical repository-relative POSIX path")
    path = root / name
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ValueError(f"runtime assets/parents must not be symlinks: {name}")
    return path


def _sha_map(value, *, label):
    if not isinstance(value, dict) or not value or any(not isinstance(name, str) or not _digest(digest) for name, digest in value.items()):
        raise ValueError(f"invalid {label} SHA-256 mapping")
    return value


def _inventory(root, model):
    from spanver.model_features import ModelUnavailable, weights_files

    directory = model.get("encoder_directory")
    path = _path(root, directory)
    if not (directory == "models" or directory.startswith("models/")):
        raise ValueError("encoder_directory must be inside models/")
    try:
        encoder_files = tuple(item.relative_to(root).as_posix() for item in weights_files(path))
    except ModelUnavailable as error:
        raise ValueError("runtime encoder inventory is unavailable/unsafe") from error
    package_files = {item.relative_to(root).as_posix() for item in (root / "spanver").rglob("*")
                     if item.suffix in {".py", ".json", ".zlib"} and "__pycache__" not in item.parts}
    if not REQUIRED_CODE <= package_files:
        raise ValueError("required runtime code inventory is incomplete")
    components = {**COMPONENT_FILES, "encoder": encoder_files}
    expected_names = package_files | {name for names in components.values() for name in names}
    files = _sha_map(model.get("runtime_files_sha256"), label="runtime model/config")
    if set(files) != expected_names:
        raise ValueError("runtime model/config SHA inventory must cover exactly ALL shipped code and required learned assets")
    # Validate every path/type before any runtime-asset hash. An arbitrary JSONL
    # inserted in the manifest must not be opened even to discover a bad SHA.
    paths = {name: _regular_file(_path(root, name)) for name in sorted(expected_names)}
    actual = {name: sha256(path) for name, path in paths.items()}
    if actual != files:
        raise ValueError("model/config provenance mismatch: runtime file bytes changed")
    return actual, components


def _ci_identity(source):
    if not isinstance(source, dict):
        raise ValueError("component evidence requires a CI identity")
    run_id, source_sha, attempt = source.get("run_id"), source.get("sha"), str(source.get("run_attempt", ""))
    if (not isinstance(run_id, str) or not run_id.isascii() or not run_id.isdigit() or int(run_id) < 1
            or not attempt.isascii() or not attempt.isdigit() or int(attempt) < 1
            or not isinstance(source_sha, str) or HEX40.fullmatch(source_sha) is None
            or source.get("run_url") != RUN_PREFIX + run_id
            or source.get("event") not in {"workflow_dispatch", "schedule"}):
        raise ValueError("component evidence requires an exact manual/nightly CI run ID/attempt/URL/source SHA")
    return {**{key: source[key] for key in ("run_id", "run_url", "sha", "event")}, "run_attempt": attempt}


def check(data_manifest, model_manifest, *, root=None):
    root = Path(root if root is not None else ROOT).resolve()
    if not isinstance(model_manifest, dict) or not model_manifest.get("runtime_files_sha256"):
        raise ValueError("missing complete runtime model/config SHA manifest; component candidates cannot authorize held")
    if (model_manifest.get("schema") != SCHEMA or model_manifest.get("runtime_profile") != PROFILE
            or model_manifest.get("complete_runtime_provenance") is not True):
        raise ValueError("missing complete versioned runtime provenance/profile; legacy attestations are not accepted")
    frozen, approval = load_approved_freeze(root=root)
    outputs = frozen.get("outputs")
    if not isinstance(outputs, dict) or not {"train.jsonl", "val.jsonl", HELD_FILE} <= set(outputs):
        raise ValueError("approved freeze is missing train/val/held outputs")
    expected_data = _sha_map({name: outputs[name].get("sha256") if isinstance(outputs[name], dict) else None
                             for name in ("train.jsonl", "val.jsonl")}, label="training data")
    if not isinstance(outputs[HELD_FILE], dict) or not _digest(outputs[HELD_FILE].get("sha256")):
        raise ValueError("approved freeze is missing the exact held SHA-256")
    if (not isinstance(data_manifest, dict) or data_manifest.get("all_pass") is not True
            or data_manifest.get("version") != frozen["version"]
            or not isinstance(data_manifest.get("outputs"), dict)
            or not {"train.jsonl", "val.jsonl"} <= set(data_manifest["outputs"])
            or any(name not in outputs or value != outputs[name] for name, value in data_manifest["outputs"].items())):
        raise ValueError("evaluation manifest is not the approved clean data freeze")
    expected_metadata = {"training_data_sha256": expected_data, "data_version": frozen["version"],
                         "approved_data_manifest_sha256": approval["approved_data_manifest_sha256"],
                         "protected_data_used_for_selection": False}
    if any(model_manifest.get(key) != value for key, value in expected_metadata.items()) or model_manifest.get("protected_data_used_for_selection") is not False:
        raise ValueError("model was not trained/selected on the approved frozen clean train/val registry")
    entries = model_manifest.get("components")
    if not isinstance(entries, dict) or set(entries) != REQUIRED_COMPONENTS:
        raise ValueError("complete runtime requires evidence for every mandatory learned component")
    files, components = _inventory(root, model_manifest)
    runtime_code = {name: value for name, value in files.items() if name.endswith(".py")}
    identities = {}
    for component in sorted(REQUIRED_COMPONENTS):
        entry = entries[component]
        evidence_name = f"data/runtime_evidence/{component}.json"
        expected_files = {name: files[name] for name in components[component]}
        if (not isinstance(entry, dict) or entry.get("evidence_file") != evidence_name
                or not _digest(entry.get("evidence_sha256")) or entry.get("runtime_files_sha256") != expected_files):
            raise ValueError(f"missing/bad bound runtime component evidence: {component}")
        path = _regular_file(_path(root, evidence_name))
        if sha256(path) != entry["evidence_sha256"]:
            raise ValueError(f"component evidence SHA mismatch: {component}")
        evidence = _object(path)
        if (evidence.get("schema") != EVIDENCE_SCHEMA or evidence.get("component") != component
                or any(evidence.get(flag) is not True for flag in ("all_pass", "deterministic", "saved_artifact_validation_recomputed", "retrained_from_scratch"))
                or evidence.get("protected_data_used_for_selection") is not False
                or evidence.get("training_split") != "train" or evidence.get("selection_split") != "val"
                or evidence.get("runtime_files_sha256") != expected_files or evidence.get("runtime_code_sha256") != runtime_code
                or any(evidence.get(key) != value for key, value in expected_metadata.items())):
            raise ValueError(f"incomplete/legacy/component-only runtime evidence: {component}")
        identities[component] = {**_ci_identity(evidence.get("provenance")), "evidence_sha256": entry["evidence_sha256"]}
    # Static compatibility, without allocating a model or unpickling a tensor.
    from spanver.model_features import weights_sha
    from spanver.model_score import HeadMissing, load_head
    encoder_sha = weights_sha(root / model_manifest["encoder_directory"])
    try:
        head = load_head(root / "artifacts/model_head.json")
    except HeadMissing as error:
        raise ValueError("runtime head schema/encoder binding is invalid") from error
    if model_manifest.get("encoder_bundle_sha256") != encoder_sha or head["weights_sha256"] != encoder_sha:
        raise ValueError("runtime encoder/tokenizer/head binding mismatch")
    return {"schema": SCHEMA, "runtime_profile": PROFILE, **expected_metadata,
            "runtime_files_sha256": files, "component_evidence": identities, "encoder_bundle_sha256": encoder_sha,
            "held_dataset": {"name": HELD_FILE, "sha256": outputs[HELD_FILE]["sha256"]},
            "scope": "Complete static lineage attestation only; not authenticated CI evidence or quality/M1-M20 acceptance."}


def _github_json(endpoint):
    result = subprocess.run(["gh", "api", endpoint], check=True, capture_output=True, text=True, timeout=30)
    return json.loads(result.stdout)


def verify_ci_lineage(lineage, *, api=None):
    """Authenticate exact public report bytes against successful original CI.

    No artifact redirects, issue-comment substitution, dataset/weights download,
    or trust in a self-declared run URL. A missing API permission/report fails.
    This authenticates evidence transport/identity, not the honesty of arbitrary
    training code; producers and upstream origins still require review.
    """
    from tools.annotate_evidence import TITLE
    from tools.fetch_ci_evidence import REPOSITORY, reconstruct

    api = api or _github_json
    entries = lineage.get("component_evidence")
    if not isinstance(entries, dict) or set(entries) != REQUIRED_COMPONENTS:
        raise ValueError("CI authentication requires every mandatory runtime component")
    for identity in entries.values():
        _ci_identity(identity)
        if not _digest(identity.get("evidence_sha256")):
            raise ValueError("CI authentication requires exact evidence SHA-256")
    cache, authenticated = {}, {}
    for component, identity in sorted(entries.items()):
        run_id = identity["run_id"]  # already validated digits, never an arbitrary URL
        try:
            if run_id not in cache:
                base = f"repos/{REPOSITORY}"
                run = api(f"{base}/actions/runs/{run_id}")
                if (str(run.get("id")) != run_id or run.get("status") != "completed" or run.get("conclusion") != "success"
                        or run.get("event") not in {"workflow_dispatch", "schedule"}):
                    raise ValueError("component training run is not a successful completed manual/nightly CI run")
                jobs, page = [], 1
                while True:
                    batch = api(f"{base}/actions/runs/{run_id}/jobs?per_page=100&page={page}")["jobs"]
                    jobs.extend(batch)
                    if len(batch) < 100:
                        break
                    page += 1
                    if page > 20:
                        raise ValueError("excessive CI jobs for a runtime evidence run")
                groups = {}
                for job in jobs:
                    if job.get("conclusion") != "success":
                        continue
                    job_id = str(job["id"])
                    if not job_id.isascii() or not job_id.isdigit():
                        raise ValueError("invalid CI job ID")
                    page = 1
                    while True:
                        batch = api(f"{base}/check-runs/{job_id}/annotations?per_page=100&page={page}")
                        for annotation in batch:
                            if annotation.get("title") != TITLE:
                                continue
                            frame = json.loads(annotation["message"])
                            if frame.get("name") != "runtime-component-verification.json":
                                continue
                            if (_ci_identity(frame.get("source")) != {key: identity[key] for key in ("run_id", "run_url", "sha", "event", "run_attempt")}):
                                raise ValueError("runtime evidence annotation source does not match the pinned original run/attempt")
                            groups.setdefault((job_id, frame["sha256"]), []).append(frame)
                        if len(batch) < 100:
                            break
                        page += 1
                        if page > 20:
                            raise ValueError("excessive CI annotations for a runtime evidence run")
                cache[run_id] = run, groups
            run, groups = cache[run_id]
            if (run.get("head_sha") != identity["sha"] or run.get("html_url") != identity["run_url"]
                    or run.get("event") != identity["event"] or str(run.get("run_attempt")) != identity["run_attempt"]):
                raise ValueError("runtime component CI metadata/source/attempt mismatch")
            matches = [frames for (_job, digest), frames in groups.items() if digest == identity["evidence_sha256"]]
            if len(matches) != 1:
                raise ValueError("exact pinned runtime component report is missing or ambiguous in successful CI Checks")
            raw = reconstruct(matches[0])
            if json.loads(raw).get("component") != component:
                raise ValueError("authenticated runtime report has a different component")
            authenticated[component] = {**identity, "ci_report_authenticated": True}
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError, zlib.error) as error:
            raise ValueError(f"cannot authenticate runtime component {component}: {type(error).__name__}: "
                             + (str(error) if isinstance(error, ValueError) else "CI metadata/evidence unavailable")) from error
    return {"all_pass": True, "components": authenticated,
            "scope": "Original successful CI run/attempt and exact public report SHA authenticated; not detector quality or a proof of training-code honesty."}


def validate_runtime(data_manifest="data/frozen_manifest.json", model_manifest="data/runtime_provenance.json", *, root=None):
    """Canonical public metadata + authenticated CI; no held JSONL aliases."""
    root = Path(root if root is not None else ROOT).resolve()
    paths = []
    for name, allowed in ((data_manifest, {"data/frozen_manifest.json", "out/data/manifest.json"}),
                          (model_manifest, {"data/runtime_provenance.json"})):
        candidate = Path(name)
        if candidate.is_absolute():
            try:
                name = candidate.relative_to(root).as_posix()
            except ValueError as error:
                raise ValueError("runtime metadata must be inside the repository") from error
        if str(name) not in allowed:
            raise ValueError("only canonical public runtime/data manifests are allowed")
        paths.append(_path(root, str(name)))
    lineage = check(*(_object(path) for path in paths), root=root)
    lineage["ci_verification"] = verify_ci_lineage(lineage)
    return lineage


def main(argv=None, *, root=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-manifest", default="data/frozen_manifest.json")
    parser.add_argument("--model-manifest", default="data/runtime_provenance.json")
    parser.add_argument("--output", default="out/metrics/model-provenance.json")
    args = parser.parse_args(argv)
    root = Path(root if root is not None else ROOT).resolve()
    output_name = Path(args.output)
    if output_name.is_absolute():
        try:
            output_name = output_name.relative_to(root)
        except ValueError:
            parser.error("report output must be inside repository out/")
    try:
        output = _path(root, output_name.as_posix())
        if (not output_name.as_posix().startswith("out/") or output.suffix != ".json"
                or output_name.as_posix().startswith("out/data/")):
            raise ValueError("report output must be a JSON file inside repository out/, never the data registry")
        if output.exists():
            _regular_file(output)
    except ValueError as error:
        parser.error(str(error))
    report = {"provenance": provenance(), "all_pass": False, "quality_acceptance": False, "ci_evidence_authenticated": False}
    try:
        report["lineage"] = validate_runtime(args.data_manifest, args.model_manifest, root=root)
        report["ci_evidence_authenticated"] = True
        report["all_pass"] = True
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        report["error"] = str(error)
        report["next_action"] = "Retrain/verify EVERY runtime component on the approved train/val registry; do not run held with legacy or partial provenance."
    write_json(output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
