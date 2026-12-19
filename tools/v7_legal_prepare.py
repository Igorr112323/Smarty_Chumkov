# SPDX-License-Identifier: MIT
"""TRAIN-only legal source adapter for a FUTURE sealed common-wave CI job.

There is intentionally no standalone workflow, dispatch, downloader, training
CLI or local corpus switch. Source transport must be bound by the common wave
BEFORE this adapter is called. The user's limited source resolution is
recorded. A still-unsealed common wave or incomplete wave5 is not permission
to start arbitrary legal data work.

The catalog CLI has guard/catalog only. The common runner may also authenticate
its source/fit/collector stages without opening XML. All authenticate the scope
before payload access. Pure XML parsing is exposed solely for authored fixtures.
Never imports training_registry.load_registry (which would also open VAL).
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver import v7_legal_distortions as legal, v7_legal_source_policy as policy
from spanver.v7_inputs import canonical, opaque_isolation, strict_json, valid_sha
from tools.protocol_common import _append_access_record, provenance, sha256, write_json

REPOSITORY = "Igorr112323/Smarty_Chumkov"
BRANCH = "arena/a09b0669-smarty-chumkov"
PLAN = "data/v7_legal_next_wave_plan.json"
APPROVAL = "data/v7_legal_source_approval.json"
# Deliberately NOT created by this amendment. Neither a legal-only workflow nor
# a caller boolean can replace a sealed, source-pinned, complete common wave.
COMMON_PLAN = "data/v7_next_common_wave_plan.json"
LICENSE_RESOLUTION = "data/v7_legal_source_resolution.json"
EXCLUSIONS = "data/v7_legal_source_exclusions.json"
SUCCESSOR_AUTHORIZATION = "data/v7_wave6_authorization.json"
WORKFLOW = ".github/workflows/v7-next-common-wave.yml"
SOURCE_MANIFEST = "out/v7-next-common-wave/legal-source/source-manifest.json"
SOURCE_DIRECTORY = "out/v7-next-common-wave/legal-source"
OUT = "out/v7-next-common-wave/legal-catalog"
REQUIRED_WAVE5_LANES = {"gbm-small", "base", "gbm-small-base", "start-end", "gold-augmentation", "gold-repeat-control"}
MAX_XML_BYTES = 32 * 1024 * 1024
MAX_XML_FILES = 400000
MAX_TOTAL_XML_BYTES = 16 * 1024**3
REQUIRED_PINS = {"spanver/v7_legal_distortions.py", "tools/v7_legal_prepare.py", APPROVAL,
                 "spanver/v7_inputs.py", "spanver/v7_span_style.py", "tools/data_quality.py",
                 "tools/protocol_common.py", "tests/conftest.py", "tests/isolation/unit_data_guard.py",
                 "tests/isolation/sitecustomize.py", "requirements-ci.txt",
                 "tests/test_v7_legal_distortions.py", "tests/test_v7_legal_prepare.py",
                 "docs/protocol/v7-legal-next-wave.md", "data/protected_fingerprints.json",
                 LICENSE_RESOLUTION, EXCLUSIONS, SUCCESSOR_AUTHORIZATION,
                 "spanver/v7_legal_source_policy.py", "tests/test_v7_legal_source_policy.py"}


def regular(path):
    path = Path(path)
    if (path.is_symlink() or any(p.is_symlink() for p in path.parents)
            or not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("regular non-linked source-bound file required")
    return path


def read(path):
    return strict_json(regular(path).read_bytes())


def gh(path):
    import json
    import subprocess
    return json.loads(subprocess.check_output(["gh", "api", "repos/" + REPOSITORY + "/" + path]))


def context():
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE") != "1"
            or os.environ.get("SPANVER_V7_NEXT_COMMON_STAGE") not in {
                "prepare", "legal-source", "legal-catalog", "legal-packet", "legal-fit", "legal-meta", "combinations", "collect"}):
        raise ValueError("real legal work requires separately sealed first-attempt common-wave manual CI")


def checked_plan(*, root=ROOT):
    root = Path(root)
    p = read(root / PLAN)
    if (p.get("schema") != "v7-legal-next-common-wave-amendment-v1"
            or p.get("registration") != "v7-next-common-legal-001"
            or p.get("generator") != legal.VERSION or p.get("truth_scope") != legal.TRUTH_SCOPE
            or p.get("parameters") != {"distorted_pairs": 8000, "paired_clean_pairs": 8000,
                "distorted_pairs_per_type": 1000, "maximum_histogram_TV": 0.05,
                "minimum_source_act_groups": 1000, "maximum_candidates_per_act": 8,
                "review_contrasts_per_type": 6}
            or p.get("distortion_types") != list(legal.KINDS)
            or any(p.get(k) is not False for k in ("standalone_dispatch_authorized", "training_authorized",
                "OOF_authorized", "VAL_authorized", "held_authorized", "release_authorized"))):
        raise ValueError("exact pending next-COMMON-wave legal amendment required")
    pins = p.get("files_sha256")
    if not isinstance(pins, dict) or set(pins) != REQUIRED_PINS:
        raise ValueError("complete legal amendment source inventory required")
    for name, expected in pins.items():
        rel = Path(name)
        if (rel.is_absolute() or ".." in rel.parts or not valid_sha(expected)
                or sha256(regular(root / rel)) != expected):
            raise ValueError("legal amendment source pin differs: " + name)
    return p


def check_wave5_closure(report):
    if (report.get("schema") != "v7-wave5-close-OOF-v1" or report.get("complete_wave5") is not True
            or report.get("base_full5004_complete") is not True or report.get("missing") != []
            or report.get("all_pass") is not True
            or any(report.get(k) is not False for k in ("VAL_authorized", "VAL_opened", "held_opened"))):
        raise ValueError("actual complete raw-bound wave5 collector required before the next wave")
    summaries = report.get("summaries", [])
    if len(summaries) != len(REQUIRED_WAVE5_LANES) or {s.get("lane") for s in summaries} != REQUIRED_WAVE5_LANES:
        raise ValueError("every wave5 lever and control must be present")
    for s in summaries:
        if (s.get("complete_five_fold_OOF") is not True or s.get("completed_folds") != list(range(5))
                or s.get("OOF_pairs") != 551 or s.get("OOF_spans") != 213):
            raise ValueError("partial wave5 coverage cannot trigger a new common wave")
    return True


def approved_scope(*, root=ROOT, api=gh, require_manifest=True):
    """Fail closed before source IO. No current active scientific run is edited."""
    context()
    root = Path(root)
    amendment = checked_plan(root=root)
    approval = read(root / APPROVAL)
    if (approval.get("schema") != "v7-legal-source-user-approval-v1"
            or approval.get("user_selected_source") != "irlcode/RusLawOD"
            or approval.get("source_revision") != "bb7469fad96be0ccbef44d2f22f03f0745948ee0"):
        raise ValueError("exact user-selected legal source/revision required")
    if not (root / COMMON_PLAN).is_file():
        raise ValueError("next common wave is NOT sealed; no standalone legal preparation/dispatch")
    common = read(root / COMMON_PLAN)
    if common.get("execution_sealed") is not True:
        raise ValueError("next common wave is NOT sealed; actual FULL5/table/verdict still required")
    pins = common.get("files_sha256")
    if not isinstance(pins, dict) or not pins:
        raise ValueError("common execution source inventory required before any payload or API")
    for name, expected in pins.items():
        rel = Path(policy.safe_path(name))
        if not valid_sha(expected) or sha256(regular(root / rel)) != expected:
            raise ValueError("common source pin differs: " + name)
    if (common.get("schema") != "v7-next-common-wave-plan-v1" or common.get("workflow") != WORKFLOW
            or common.get("legal_amendment_sha256") != sha256(root / PLAN)
            or os.environ.get("SPANVER_V7_NEXT_COMMON_PLAN_SHA256") != sha256(root / COMMON_PLAN)
            or common.get("legal_truth_scope") != legal.TRUTH_SCOPE
            or common.get("wave6_authorization_sha256") != sha256(root / SUCCESSOR_AUTHORIZATION)
            or common.get("standalone_legal_run") is not False
            or common.get("FULL5_required") is not True
            or common.get("legal_controls") != list(legal.OOF_COMPARATORS)
            or not valid_sha(common.get("matched_schedule_binding_sha256"))
            or any(common.get(k) is not False for k in ("VAL_authorized", "held_authorized", "release_authorized"))):
        raise ValueError("one exact-source predeclared COMMON wave required, never VAL/held authority")
    # The user has resolved the project scope, NOT granted a general waiver.
    # BOTH notices and per-file exclusions remain mandatory at source intake.
    resolution = read(root / LICENSE_RESOLUTION)
    exclusions = read(root / EXCLUSIONS)
    policy.validate_resolution(approval, resolution, exclusions, approval_sha256=sha256(root / APPROVAL))
    if (common.get("legal_license_resolution_sha256") != sha256(root / LICENSE_RESOLUTION)
            or resolution.get("named_exclusions_sha256") != sha256(root / EXCLUSIONS)):
        raise ValueError("source-bound limited resolution and named exclusion SHA-256 required")
    successor = read(root / SUCCESSOR_AUTHORIZATION)
    if (successor.get("schema") != "v7-wave6-common-user-authorization-v1"
            or successor.get("no_new_user_approval_required_for_common_wave6") is not True
            or successor.get("source_scope_resolution_sha256") != sha256(root / LICENSE_RESOLUTION)
            or any(successor.get(k) is not False for k in ("VAL_authorized", "held_authorized", "release_authorized"))):
        raise ValueError("exact authorized wave6 successor required, never VAL/held authority")
    closure = common.get("wave5_closure", {})
    predecessor = successor.get("wave5", {})
    if (closure.get("run_id") != predecessor.get("run_id")
            or closure.get("head_sha") != predecessor.get("source_sha")):
        raise ValueError("closure must belong to the exact authorized wave5 predecessor, not an arbitrary run")
    path = closure.get("report_path", "")
    rel = Path(path)
    if (not path or rel.is_absolute() or ".." in rel.parts
            or not valid_sha(closure.get("report_sha256"))
            or sha256(regular(root / rel)) != closure["report_sha256"]):
        raise ValueError("pinned authenticated actual wave5 closure aggregate required")
    report = read(root / rel)
    check_wave5_closure(report)
    prior = api("actions/runs/" + str(closure["run_id"]))
    if (prior.get("status") != "completed" or prior.get("head_branch") != BRANCH
            or prior.get("head_sha") != closure["head_sha"] or prior.get("run_attempt") != 1
            or prior.get("event") != "workflow_dispatch"
            or str(report.get("provenance", {}).get("run_id")) != str(prior["id"])
            or str(report["provenance"].get("run_attempt")) != "1"
            or report["provenance"].get("sha") != prior["head_sha"]):
        raise ValueError("terminal source-authenticated actual collector, not job success alone")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    if (current.get("path") != WORKFLOW or current.get("head_sha") != os.environ["GITHUB_SHA"]
            or current.get("head_branch") != BRANCH or current.get("run_attempt") != 1
            or current.get("event") != "workflow_dispatch"
            or not re.fullmatch(r"v7-next-common-[a-z0-9-]+", common.get("registration", ""))
            or current.get("display_title") != "V7 next common wave / " + common["registration"]):
        raise ValueError("exact newly sealed common-wave workflow identity required")
    history = api("actions/workflows/" + Path(WORKFLOW).name + "/runs?event=workflow_dispatch&per_page=100")
    runs = history.get("workflow_runs", [])
    own = [r for r in runs if r.get("head_branch") == BRANCH and r.get("display_title") == current["display_title"]]
    if (history.get("total_count") != len(runs) or len(own) != 1
            or str(own[0].get("id")) != os.environ["GITHUB_RUN_ID"]):
        raise ValueError("one source-bound common-wave dispatch; no favorable manual repeat")
    if require_manifest and not valid_sha(common.get("legal_source_manifest_sha256")):
        # Source bytes are first observed INSIDE this same authorized dispatch.
        # Do not create a circular committed plan->unknown payload SHA dependency
        # or accept a caller-provided XML directory in its place.
        from tools.v7_legal_transport import SEAL_SPEC
        if common.get("legal_source_manifest_binding") != SEAL_SPEC:
            raise ValueError("common source job must seal SHA-256 manifest BEFORE XML reads")
        seal_path = root / SEAL_SPEC["path"]
        _journal(root / SOURCE_DIRECTORY / "seal-access.jsonl", {
            "phase": "intent_before_runtime_source_seal_read", "provenance": provenance(),
            "common_plan_sha256": sha256(root / COMMON_PLAN), "VAL_or_held_to_be_opened": False})
        seal = read(seal_path)
        prov = seal.get("provenance", {})
        if (seal.get("schema") != SEAL_SPEC["schema"] or seal.get("producer_job") != "legal_source"
                or seal.get("common_plan_sha256") != sha256(root / COMMON_PLAN)
                or seal.get("manifest_path") != SOURCE_MANIFEST or not valid_sha(seal.get("manifest_sha256"))
                or seal.get("XML_parsing_started") is not False or seal.get("volume_count") != 5
                or prov.get("sha") != os.environ["GITHUB_SHA"]
                or str(prov.get("run_id")) != os.environ["GITHUB_RUN_ID"] or str(prov.get("run_attempt")) != "1"
                or os.environ.get("GITHUB_JOB") != "legal_source"):
            raise ValueError("same-run/source/plan legal_source seal required before XML admission")
        common = {**common, "legal_source_manifest_sha256": seal["manifest_sha256"],
                  "runtime_source_seal_sha256": sha256(seal_path)}
    return amendment, common


def decode_ruslawod_xml(raw, *, identifier, payload_sha256):
    """Pure source-schema adapter; assumes caller authenticated/logged the bytes.

    Only original textIPS, not taggedTextIPS, translations, generated legal
    prose, contracts, commentaries or arbitrary similarly named XML fields.
    Official-act identity is issuer+date+number, NOT the mutable portal ND ID.
    """
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_XML_BYTES:
        raise ValueError("bounded plain source XML without entity/DTD declarations required")
    # Reject UTF-16/NUL encodings rather than letting a byte-regex miss a DTD.
    text = raw.decode("utf-8-sig")
    if "\x00" in text or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.I):
        raise ValueError("UTF-8 source XML without entity/DTD declarations required")
    tree = ET.fromstring(text)
    if tree.tag != "act":
        raise ValueError("original RusLawOD act schema required")
    identity = tree.find("./meta/identification")
    text_node = tree.find("./body/textIPS")
    if identity is None or text_node is None or len(tree.findall("./body/textIPS")) != 1:
        raise ValueError("one exact source textIPS and legal-act identity required")
    def value(tag):
        node = identity.find(tag)
        return node.get("val", "").strip() if node is not None else ""
    if value("is_widely_used") != "1":
        return None, "not_source_marked_widely_used"
    fields = [value(k) for k in ("issuedByIPS", "docdateIPS", "docNumberIPS")]
    if not all(fields) or not re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", fields[1]):
        return None, "incomplete_stable_legal_identity"
    heading = identity.find("headingIPS")
    title = "".join(heading.itertext()).strip() if heading is not None else ""
    text = "".join(text_node.itertext())
    if not text.strip():
        return None, "empty_original_textIPS"
    family = "ruslawod-act-" + legal.digest([normalized_identity(v) for v in fields])
    return legal.document(identifier, text, title=title, payload_sha256=payload_sha256, family_id=family), None


def normalized_identity(value):
    from tools.data_quality import normalized
    return normalized(value)


def _journal(path, row):
    _append_access_record(path, row)  # durable flush/fsync BEFORE any payload hashing


def catalog_sources(*, root=ROOT, api=gh):
    amendment, common = approved_scope(root=root, api=api)
    root = Path(root)
    output = root / OUT
    if output.exists() or output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError("fresh non-linked legal output required; no favorable regeneration")
    output.mkdir(parents=True, exist_ok=False)
    journal = output / "access.jsonl"
    identity = {"schema": "v7-legal-source-access-v1", "provenance": provenance(),
                "common_plan_sha256": sha256(root / COMMON_PLAN), "legal_amendment_sha256": sha256(root / PLAN),
                "VAL_or_held_to_be_opened": False}
    # Even the payload manifest is an authenticated, separately journalled input.
    _journal(journal, {**identity, "phase": "intent_before_source_manifest_hash"})
    manifest_path = regular(root / SOURCE_MANIFEST)
    if sha256(manifest_path) != common["legal_source_manifest_sha256"]:
        raise ValueError("sealed legal source manifest SHA-256 differs")
    manifest = read(manifest_path)
    approval = read(root / APPROVAL)
    entries = manifest.get("xml_files")
    if (manifest.get("schema") != "v7-ruslawod-original-source-packet-v1"
            or manifest.get("source_repository") != "irlcode/RusLawOD"
            or manifest.get("source_revision") != approval["source_revision"]
            or manifest.get("source_approval_sha256") != sha256(root / APPROVAL)
            or manifest.get("legal_license_resolution_sha256") != common["legal_license_resolution_sha256"]
            or not isinstance(entries, list) or not 1 <= len(entries) <= MAX_XML_FILES):
        raise ValueError("complete source-bound original XML packet required; no arbitrary legal-file import")
    # Transport must pin actual SHA-256 for every lite volume. The upstream MD5
    # is an audit datum, never substituted for these authenticated SHA bindings.
    volumes = manifest.get("upstream_lite_volumes_sha256", {})
    expected_volumes = set(approval["upstream_payload_manifest"]["lite_volume_md5"])
    if set(volumes) != expected_volumes or not all(valid_sha(v) for v in volumes.values()):
        raise ValueError("all original source volume SHA-256 values must be sealed in CI before XML admission")
    total, paths = 0, set()
    for entry in entries:
        # Validate the EXACT manifest spelling before any XML open/hash, not
        # only after Path has normalized aliases such as xml/./act.xml.
        rel = Path(policy.safe_path(entry["path"]))
        if (rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() != ".xml"
                or str(rel) in paths or not valid_sha(entry.get("sha256"))
                or type(entry.get("bytes")) is not int or not 1 <= entry["bytes"] <= MAX_XML_BYTES):
            raise ValueError("unique bounded original XML entries and SHA-256 values required")
        paths.add(str(rel))
        total += entry["bytes"]
    if total > MAX_TOTAL_XML_BYTES:
        raise ValueError("explicit source resource budget exceeded; do not silently shrink the registered pool")
    _journal(journal, {**identity, "phase": "source_manifest_authorized", "sha256": common["legal_source_manifest_sha256"],
                       "xml_files": len(entries), "total_xml_bytes": total})
    from collections import Counter
    docs, filtered, file_exclusions = [], Counter(), []
    exclusion_registry = read(root / EXCLUSIONS)
    exclusion_evidence = {"schema": "v7-legal-actual-named-exclusions-v1",
        "source_revision": policy.REVISION, "source_manifest_sha256": common["legal_source_manifest_sha256"],
        "registry_sha256": sha256(root / EXCLUSIONS), "excluded_XML_files": file_exclusions,
        "other_materials_excluded_from_training": exclusion_registry["named_files"]}
    write_json(output / "named-file-exclusions.json", exclusion_evidence)
    for entry in sorted(entries, key=lambda e: legal.digest([legal.VERSION, "xml-order", e["path"]])):
        _journal(journal, {**identity, "phase": "intent_before_XML_hash", "path": entry["path"], "expected_sha256": entry["sha256"]})
        path = regular(root / SOURCE_DIRECTORY / entry["path"])
        if path.stat().st_size != entry["bytes"]:
            raise ValueError("source XML size differs; never skip a changed payload")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("source XML SHA-256 differs; no corpus or label repair")
        _journal(journal, {**identity, "phase": "XML_authorized", "path": entry["path"], "sha256": entry["sha256"]})
        excluded = policy.exclusion(entry["path"], raw, exclusion_registry)
        if excluded is not None:
            # Persist EVERY actual name immediately. A later malformed XML,
            # isolation/quota failure or interrupted job cannot erase it.
            _journal(journal, {**identity, "phase": "file_excluded_before_generation", "exclusion": excluded})
            file_exclusions.append(excluded)
            write_json(output / "named-file-exclusions.json", exclusion_evidence)
            filtered["explicit_conflicting_file_notice"] += 1
            continue
        doc, reason = decode_ruslawod_xml(raw, identifier=entry["path"], payload_sha256=entry["sha256"])
        if doc is None:
            filtered[reason] += 1
        else:
            docs.append(doc)
    # No source text/notice excerpt is copied into named exclusion evidence;
    # the fsynced access journal also retains each exclusion independently.
    parents, candidates, report = legal.catalog(docs)
    source_attribution = policy.attribution(approval_sha256=sha256(root / APPROVAL),
        resolution_sha256=sha256(root / LICENSE_RESOLUTION), exclusions_sha256=sha256(root / EXCLUSIONS))
    policy.attach(parents, candidates, source_attribution)
    report["source_attribution"] = source_attribution
    report["individually_excluded_XML_files"] = file_exclusions
    protected = opaque_isolation(parents + candidates, read(root / "data/protected_fingerprints.json"))
    report["opaque_protected_source_isolation"] = protected
    for name, rows in (("source-parents.jsonl", parents), ("candidates.jsonl", candidates)):
        with (output / name).open("xb") as handle:
            for row in rows:
                handle.write(canonical(row) + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
    report.update(schema="v7-legal-catalog-preparation-v1", provenance=provenance(),
        legal_amendment_sha256=sha256(root / PLAN), common_plan_sha256=sha256(root / COMMON_PLAN),
        source_manifest_sha256=common["legal_source_manifest_sha256"], source_filter_counts=dict(sorted(filtered.items())),
        outputs={name: {"sha256": sha256(output / name), "bytes": (output / name).stat().st_size}
                 for name in ("source-parents.jsonl", "candidates.jsonl", "named-file-exclusions.json")},
        source_XML_files_read=len(entries), generated_training_packet=False,
        target_distorted_pairs=amendment["parameters"]["distorted_pairs"],
        gold_style_selection_pending_own_A=True, source_text_is_current_law_warranty=False,
        dataset_admitted_for_training=False, model_fitting_performed=False, VAL_or_held_opened=False)
    write_json(output / "catalog-report.json", report)
    _journal(journal, {**identity, "phase": "catalog_completed_NOT_training_admission", "report_sha256": sha256(output / "catalog-report.json")})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("guard", "catalog"), required=True)
    args = parser.parse_args()
    if args.stage == "guard":
        approved_scope()
        print("Source-bound next common-wave legal catalog scope only; no fitting/VAL/held")
    else:
        catalog_sources()


if __name__ == "__main__":
    main()
