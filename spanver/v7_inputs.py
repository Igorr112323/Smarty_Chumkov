"""Original V7 TRAIN-only byte decoding and label-blind source partitions.

No file, network, registry, tokenizer, model or fitting IO. The caller must
authenticate and log the exact CI artifact BEFORE supplying payload bytes.
This is not a loader for a mixed TRAIN/VAL registry or a semantic relabeler.
"""
import hashlib
import json
import re

from tools.data_quality import document_keys, inspect_strict

PARENT_FIELDS = ("derived_from_pair_id", "source_pair_id", "source_pair", "base_pair_id", "donor_pair_id", "parent_pair_id")
PARENT_LIST_FIELDS = ("ancestor_pair_ids", "source_pair_ids", "donor_pair_ids", "parent_pair_ids")
HASH_FIELDS = ("source_document_sha256", "donor_document_sha256")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError("duplicate input JSON key")
            result[key] = value
        return result
    def invalid(_): raise ValueError("nonfinite input JSON value")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def decode_gold(raw, contract):
    """No reordering, deduplication, coordinate conversion, clipping or repair.

    Byte identity is checked BEFORE deserialization; parsed item/order/label
    identity is checked again. For real gold the runner hard-pins551/213 and the
    original payload/reference hashes, not a user-supplied arbitrary contract.
    Authored tests exercise this pure function on their own tiny byte strings.
    """
    if (not isinstance(raw, bytes) or not isinstance(contract, dict)
            or set(contract) != {"sha256", "bytes", "pairs", "spans", "reference_sha256"}
            or not valid_sha(contract["sha256"]) or not valid_sha(contract["reference_sha256"])
            or any(type(contract[k]) is not int or contract[k] < 0 for k in ("bytes", "pairs", "spans"))
            or contract["pairs"] < 1 or contract["bytes"] < 1):
        raise ValueError("explicit complete TRAIN gold byte/reference contract required")
    if len(raw) != contract["bytes"] or hashlib.sha256(raw).hexdigest() != contract["sha256"]:
        raise ValueError("unchanged original TRAIN gold payload bytes required before parsing")
    body = strict_json(raw)
    if (not isinstance(body, dict) or set(body) != {"schema", "dataset_name", "items"}
            or body["schema"] != "v6-auto-QC-candidate-dataset-v1" or body["dataset_name"] != "gold-qc"
            or not isinstance(body["items"], list) or len(body["items"]) != contract["pairs"]
            or any(not isinstance(row, dict) or row.get("split") != "train" for row in body["items"])):
        raise ValueError("every and only the registered TRAIN gold row in original order required")
    rows = body["items"]
    if digest(rows) != contract["reference_sha256"]:
        raise ValueError("TRAIN reference membership/order/metadata/labels differ")
    qc = inspect_strict(rows, preserve_evaluation_membership=True)
    if not qc["ok"] or qc["spans"] != contract["spans"]:
        raise ValueError("exact gold geometry/counts required; no silent fixes")
    return rows, qc


def input_keys(row):
    if (not isinstance(row, dict) or not isinstance(row.get("pair_id"), str) or not row["pair_id"]
            or row.get("split") != "train" or any(not isinstance(row.get(k), str) or not row[k].strip()
                                                for k in ("document_text", "model_output"))):
        raise ValueError("nonempty TRAIN inputs/identity required for source components")
    if row.get("doc_ids") is not None and (not isinstance(row["doc_ids"], list)
            or any(isinstance(i, bool) or not isinstance(i, (str, int)) or not str(i) for i in row["doc_ids"])):
        raise ValueError("document identities must be an explicit list of nonempty text/integers")
    keys = document_keys(row) | {"pair:" + row["pair_id"]}
    if row.get("doc_id") is not None:
        if isinstance(row["doc_id"], bool) or not isinstance(row["doc_id"], (str, int)) or not str(row["doc_id"]):
            raise ValueError("explicit document identity must be nonempty text/integer")
        keys.add("id:" + str(row["doc_id"]))
    if row.get("source_group") is not None:
        if not isinstance(row["source_group"], str) or not row["source_group"]:
            raise ValueError("explicit constructed source group must be nonempty text")
        keys.add("group:" + row["source_group"])
    for name in HASH_FIELDS:
        if row.get(name) is not None:
            if not valid_sha(row[name]): raise ValueError("explicit source/donor document hash required")
            keys.add("raw:" + row[name])
    return keys


def lineage_index(rows):
    """Resolve all explicit available source/donor ancestors; unknown/cycle FAIL.

    Never infer missing donor identities from a corpus name. Auxiliary data
    must be separately admitted and joined before fit-local exclusion; it may
    not be used to move a frozen gold target to a convenient different fold.
    """
    if not isinstance(rows, list) or not rows:
        raise ValueError("explicit nonempty admitted TRAIN source population required")
    index = {}
    for row in rows:
        input_keys(row)
        if row["pair_id"] in index: raise ValueError("unique source population required")
        index[row["pair_id"]] = row
    memo, active = {}, set()
    def resolve(pid):
        if pid not in index: raise ValueError("explicit source/donor ancestor absent from admitted TRAIN")
        if pid in active: raise ValueError("cyclic source/donor lineage")
        if pid in memo: return memo[pid]
        active.add(pid); row = index[pid]; keys = input_keys(row); parents = []
        for name in PARENT_FIELDS:
            if row.get(name) is not None:
                if not isinstance(row[name], str) or not row[name]: raise ValueError("nonempty source/donor parent ID required")
                parents.append(row[name])
        for name in PARENT_LIST_FIELDS:
            if row.get(name) is not None:
                if not isinstance(row[name], list) or any(not isinstance(i, str) or not i for i in row[name]):
                    raise ValueError("explicit source/donor ancestor list required")
                parents.extend(row[name])
        for parent in parents: keys |= resolve(parent)
        active.remove(pid); memo[pid] = frozenset(keys)
        return memo[pid]
    for pid in index: resolve(pid)
    return memo


def opaque_isolation(rows, fingerprints):
    if not isinstance(fingerprints, dict) or not isinstance(fingerprints.get("roles"), dict) or not fingerprints["roles"]:
        raise ValueError("registered nonempty opaque protected-role fingerprints required")
    blocked = set()
    for role in fingerprints["roles"].values():
        if (not isinstance(role, dict) or not isinstance(role.get("pair_ids"), list) or not isinstance(role.get("document_keys"), list)
                or any(not isinstance(i, str) or not i for i in role["pair_ids"] + role["document_keys"])):
            raise ValueError("complete opaque protected IDs/document keys required")
        blocked.update(role["document_keys"]); blocked.update("pair:" + i for i in role["pair_ids"])
    lineage = lineage_index(rows)
    if any(lineage[row["pair_id"]] & blocked for row in rows):
        raise ValueError("TRAIN input or transitive ancestor touches an opaque protected fingerprint")
    return {"protected_pair_or_document_or_ancestor_hits": 0, "protected_texts_or_labels_opened": False,
            "opaque_role_count": len(fingerprints["roles"])}


def components(rows):
    lineage = lineage_index(rows)
    parent, owners = list(range(len(rows))), {}
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, row in enumerate(rows):
        for key in sorted(lineage[row["pair_id"]]):
            if key in owners: parent[find(i)] = find(owners[key])
            else: owners[key] = i
    groups = {}
    for i in range(len(rows)): groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=lambda g: g[0])


def partition(rows, n, tag):
    """Label-blind size-balanced whole-source folds; no metrics/positive counts."""
    if type(n) is not int or n < 2 or not isinstance(tag, str) or not tag:
        raise ValueError("explicit fold count and preregistered tie-break tag required")
    groups = components(rows)
    if len(groups) < n: raise ValueError("not enough independent source components; do not reduce fold count")
    ordered = sorted(groups, key=lambda g: (-len(g), digest([tag, sorted(rows[i]["pair_id"] for i in g)])))
    sizes, assignment = [0] * n, {}
    for group in ordered:
        fold = min(range(n), key=lambda k: (sizes[k], k))
        for i in group: assignment[rows[i]["pair_id"]] = fold
        sizes[fold] += len(group)
    return assignment, groups, {"folds": n, "fold_sizes": sizes, "source_components": len(groups),
        "largest_component": max(map(len, groups)), "uses_labels_or_predictions": False, "assignment_sha256": digest(assignment)}


def nested_graph(rows, *, seed=20261203):
    """Proposed V7 5outer x3inner structure, NOT a fitting authorization.

    C is the next global whole-source outer fold; A is the other three folds.
    Each chain has3 fresh inner base fits and1 refit-A. Both lexical and encoder
    use EXACTLY this exclusion set, including IDF/sampler/statistics/teacher.
    Calibration C is NEVER added back after calibrating. Synthetic pretraining
    and final fits are additional ledger entries, not hidden in these20nodes.
    """
    if type(seed) is not int or seed != 20261203: raise ValueError("fixed first V7 partition seed required")
    outer, groups, summary = partition(rows, 5, f"v7-outer:{seed}")
    universe = set(outer); chains = []
    for fold in range(5):
        target = {pid for pid, f in outer.items() if f == fold}
        calibration = {pid for pid, f in outer.items() if f == (fold + 1) % 5}
        a = universe - target - calibration
        inner, _, inner_summary = partition([r for r in rows if r["pair_id"] in a], 3, f"v7-inner:{seed}:{fold}")
        tasks = []
        for k in range(3):
            predict = {pid for pid, f in inner.items() if f == k}
            tasks.append({"inner_fold": k, "fit_gold_ids": sorted(a - predict), "predict_ids": sorted(predict),
                          "excluded_gold_ids": sorted(target | calibration | predict)})
        chains.append({"outer_fold": fold, "A_fit_ids": sorted(a), "C_calibration_ids": sorted(calibration),
                       "outer_target_ids": sorted(target), "inner_OOF": tasks,
                       "refit_A": {"fit_gold_ids": sorted(a), "excluded_gold_ids": sorted(target | calibration),
                                   "predict_ids": sorted(target | calibration)},
                       "meta_fit_ids": sorted(a), "policy_fit_ids": sorted(calibration), "inner_partition": inner_summary})
    return {"schema": "v7-proposed-nested-source-DAG-v1", "seed": seed, "outer_assignment": outer,
            "source_component_indices": groups, "outer_summary": summary, "chains": chains,
            "encoder_gold_fit_nodes": 20, "lexical_gold_fit_nodes": 20, "meta_fit_nodes": 5,
            "synthetic_pretraining_and_final_fits_additional": True, "model_fitting_authorized_by_graph": False}


def validate_nested_graph(rows, graph):
    if graph != nested_graph(rows):
        raise ValueError("exact label-blind proposed5x3 source DAG required; no moved targets or added calibration fits")
    return True


def isolate_fit(admitted, candidate_ids, excluded_ids):
    """Exclude source/donor closure on BOTH sides, without changing gold folds.

    The full TRAIN-only population includes all explicit ancestors. Metadata
    admission and complete historical donor provenance are the caller's duty;
    absent or forged historical lineage is not reconstructed from labels.
    """
    if (not isinstance(candidate_ids, list) or not isinstance(excluded_ids, list)
            or any(not isinstance(i, str) or not i for i in candidate_ids + excluded_ids)
            or len(set(candidate_ids)) != len(candidate_ids) or len(set(excluded_ids)) != len(excluded_ids)):
        raise ValueError("explicit unique fit candidates and excluded identities required")
    lineage = lineage_index(admitted); index = {row["pair_id"]: row for row in admitted}
    if (set(candidate_ids) | set(excluded_ids)) - set(index):
        raise ValueError("fit/target/calibration lineage must all be admitted before exclusion")
    blocked = set().union(*(lineage[i] for i in excluded_ids)) if excluded_ids else set()
    kept = [index[i] for i in candidate_ids if not lineage[i] & blocked]
    return kept, {"considered": len(candidate_ids), "retained": len(kept),
                  "excluded_source_lineage": len(candidate_ids) - len(kept),
                  "retained_pair_order_sha256": digest([row["pair_id"] for row in kept]),
                  "excluded_ancestor_keys_sha256": digest(sorted(blocked)),
                  "transitive_closure_on_fit_and_target_sides": True,
                  "gold_partition_changed": False, "known_parent_document_donor_overlap_after_exclusion": 0}
