# SPDX-License-Identifier: MIT
"""User-limited RusLawOD source policy. Pure metadata/byte functions; no IO.

This records the user's project-scoped LICENSE-over-README decision, NOT a
universal legal opinion about license precedence or derivative-work rights.
Both notices remain attributed. Other materials and individually conflicting
files are excluded. Generator-produced answers/labels do not erase the
underlying text's attribution or permit publishing the corpus in Git.
"""
from copy import deepcopy
import hashlib
from html import unescape
from pathlib import PurePosixPath
import re
import unicodedata

from spanver.v7_inputs import digest, valid_sha

SOURCE = "irlcode/RusLawOD"
REVISION = "bb7469fad96be0ccbef44d2f22f03f0745948ee0"
LICENSE_SHA256 = "a7a49ed9c0e5138b4420a6a165c32cfa64120e88e3dda03a4a66c3a85cd34e7c"
RUSSIAN_README_SHA256 = "412fb1b248d0b369bc3a7ce0cd1f7fa90bbb6752fd95a4c5442ae3da81b28e9b"
PRIMARY_NOTICE = "CC BY 4.0; authoritative corpus LICENSE.txt for this user-approved project scope."
SECONDARY_NOTICE = "README_RUS.md states BY-NC for other materials; those materials are excluded, not silently relicensed."
CITATION = "Saveliev, Denis; Kuchakov, Ruslan (2024). The Russian Legislative Corpus. arXiv:2406.04855."
KNOWN_NONCORPUS_FILES = ("README_RUS.md", "README.md", "LICENSE.txt", "CITATION.cff", "data.txt", "md5sum.txt")
# Conservative notice filters, not a semantic judgement about the statute.
# Ambiguous matches are excluded BEFORE labels/histogram selection. Every
# actual XML exclusion is recorded by exact path+SHA, not a silent glob.
_CONFLICTS = (
    ("explicit_CC_BY_NC", re.compile(r"\bcc\s*by\s*[- ]?\s*nc\b|attribution\s*[- ]?\s*noncommercial|creativecommons\.org/licenses/by-nc(?:[-/\s]|$)", re.I)),
    ("explicit_no_derivatives", re.compile(r"\bcc\s*by\s*[- ]?\s*nd\b|attribution\s*[- ]?\s*noderivatives|creativecommons\.org/licenses/by-nd(?:[/\s]|$)", re.I)),
    ("explicit_all_rights_reserved", re.compile(r"\ball rights reserved\b|все\s+права\s+защищены", re.I)),
)


def safe_path(path):
    if (not isinstance(path, str) or not path or "\\" in path
            or any(ord(c) < 32 or ord(c) == 127 for c in path)):
        raise ValueError("exact normalized relative source path required")
    rel = PurePosixPath(path)
    if not rel.parts or rel.is_absolute() or ".." in rel.parts or str(rel) != path:
        raise ValueError("exact normalized relative source path required")
    return path


def validate_resolution(approval, resolution, exclusions, *, approval_sha256):
    if (approval.get("user_selected_source") != SOURCE or approval.get("source_revision") != REVISION
            or approval.get("metadata_files", {}).get("LICENSE.txt", {}).get("sha256") != LICENSE_SHA256
            or approval.get("metadata_files", {}).get("README_RUS.md", {}).get("sha256") != RUSSIAN_README_SHA256
            or approval.get("license_review", {}).get("status") != "resolved_for_registered_scope"
            or approval.get("license_review", {}).get("payload_import_and_training_admission_blocked") is not False
            or resolution.get("schema") != "v7-legal-source-license-resolution-v1"
            or resolution.get("status") != "resolved_for_registered_scope"
            or resolution.get("authority_kind") != "explicit_user_project_scope_decision"
            or resolution.get("source_repository") != SOURCE
            or resolution.get("not_a_general_legal_ruling") is not True
            or resolution.get("no_public_corpus_redistribution") is not True
            or resolution.get("VAL_authorized") is not False
            or resolution.get("held_authorized") is not False
            or resolution.get("source_revision") != REVISION
            or resolution.get("source_approval_sha256") != approval_sha256
            or not valid_sha(approval_sha256)
            or resolution.get("authoritative_notice") != "LICENSE.txt (CC BY 4.0)"
            or resolution.get("normative_original_text_only") is not True
            or resolution.get("TRAIN_only") is not True or resolution.get("CI_only") is not True
            or resolution.get("both_notices_in_provenance") is not True
            or resolution.get("other_materials_allowed") is not False
            or resolution.get("user_accepts_internal_CI_use_even_under_conservative_NC_reading") is not True
            or resolution.get("corpus_sale_or_redistribution_authorized") is not False
            or resolution.get("private_contracts_or_third_party_commentary_allowed") is not False
            or resolution.get("raw_or_generated_pair_text_in_public_git_allowed") is not False
            or resolution.get("unrestricted_derivative_redistribution_claimed") is not False
            or resolution.get("per_file_conflict_policy") != "exclude_exact_path_before_generation"):
        raise ValueError("exact user-limited TRAIN/CI corpus-text scope with BOTH notices required")
    if (exclusions.get("schema") != "v7-legal-source-named-exclusions-v1"
            or exclusions.get("source_revision") != REVISION
            or exclusions.get("corpus_text_field") != "body/textIPS"
            or exclusions.get("all_non_corpus_materials_excluded") is not True
            or exclusions.get("conflicting_XML_notices") != [name for name, _ in _CONFLICTS]):
        raise ValueError("source-bound named exclusion registry required")
    entries = exclusions.get("named_files", [])
    paths = [safe_path(e["path"]) for e in entries]
    if (len(paths) != len(set(paths)) or set(paths) != set(KNOWN_NONCORPUS_FILES)
            or any(e.get("allowed_as_training_input") is not False for e in entries)
            or next(e for e in entries if e["path"] == "README_RUS.md").get("notice") != "BY-NC for other materials"):
        raise ValueError("known metadata/notice files must be excluded individually from corpus inputs")
    for entry in entries:
        pinned = approval["metadata_files"][entry["path"]]
        if (entry.get("source_sha256") != pinned.get("sha256") or not valid_sha(entry.get("source_sha256"))
                or entry.get("source_git_blob_sha1") != pinned.get("git_blob_sha1")):
            raise ValueError("each excluded metadata filename must retain its original source hashes")
    return True


def exclusion(path, raw, registry):
    """Return one NAMED exclusion record, or None. No filesystem/network IO.

    Prelisted non-corpus materials need not be read at all (raw=None). Other
    XML bytes may only be passed by the CI caller AFTER its intent/hash record.
    A restrictive-looking notice inside textIPS is conservatively excluded
    too; no semantic exception or metric-dependent judgement is attempted.
    """
    safe_path(path)
    named = {e["path"]: e for e in registry["named_files"]}
    if path in named:
        return {"path": path, "reason": "named_other_material", "notice": named[path]["notice"],
                "source_bytes_need_not_be_opened": True}
    if not path.lower().endswith(".xml"):
        return {"path": path, "reason": "non_XML_other_material", "source_bytes_need_not_be_opened": True}
    if not isinstance(raw, bytes) or not raw:
        raise ValueError("original logged XML bytes required for per-file notice check")
    text = unicodedata.normalize("NFKC", raw.decode("utf-8-sig"))
    text = re.sub(r"[‐‑‒–—−]", "-", text)
    # Literal XML may split or entity-encode a license name. This is only a
    # conservative notice scan, NOT an XML/entity resolver: unescape handles
    # predefined/numeric references without loading DTDs or external entities.
    # Check BOTH raw and flattened forms so a comment notice is not lost.
    notice_text = unescape(text)
    flat = re.sub(r"<[^>]*>", " ", notice_text.replace("<!--", " ").replace("-->", " "))
    text += "\n" + notice_text + "\n" + flat
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = re.sub(r"[‐‑‒–—−]", "-", text)
    for code, pattern in _CONFLICTS:
        match = pattern.search(text)
        if match:
            return {"path": path, "reason": code, "source_sha256": hashlib.sha256(raw).hexdigest(),
                    "notice_match_sha256": hashlib.sha256(match.group().encode()).hexdigest(),
                    "source_bytes_need_not_be_opened": False}
    return None


def attribution(*, approval_sha256, resolution_sha256, exclusions_sha256):
    if not all(valid_sha(v) for v in (approval_sha256, resolution_sha256, exclusions_sha256)):
        raise ValueError("three exact source-policy SHA-256 bindings required")
    return {"schema": "v7-legal-both-notices-provenance-v1", "source": SOURCE, "revision": REVISION,
            "citation": CITATION, "primary_notice": PRIMARY_NOTICE, "secondary_notice": SECONDARY_NOTICE,
            "authoritative_license_sha256": LICENSE_SHA256, "secondary_notice_file_sha256": RUSSIAN_README_SHA256,
            "source_approval_sha256": approval_sha256, "scope_resolution_sha256": resolution_sha256,
            "named_exclusions_sha256": exclusions_sha256,
            "TRAIN_only": True, "CI_only": True, "other_materials_used": False,
            "conservative_NC_reading": "User accepts this internal CI/TRAIN scope without corpus sale/redistribution; not a general NC-compliance ruling.",
            "public_git_corpus_or_pair_text_allowed": False,
            "derivative_description": "Generator-produced edited answers and new labels; underlying source attribution retained.",
            "unrestricted_derivative_redistribution_claimed": False}


def attach(parents, candidates, binding):
    """Attach to every source/positive row; clean mates must inherit it as well."""
    expected = attribution(approval_sha256=binding["source_approval_sha256"],
                           resolution_sha256=binding["scope_resolution_sha256"],
                           exclusions_sha256=binding["named_exclusions_sha256"])
    if binding != expected:
        raise ValueError("unaltered BOTH-notices provenance required")
    for row in parents + candidates:
        row.setdefault("provenance", {})["source_attribution"] = deepcopy(binding)
    return digest(binding)
