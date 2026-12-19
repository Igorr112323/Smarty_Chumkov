"""Reviewable input/import closure for automatic DEVELOPMENT metrics only.

No dataset is opened by this policy. Filename routing never grants acceptance.
The workflow's protected modes remain explicit manual dispatches with a
nonblank human reason and their original provenance / access / target gates.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUTS = "data/ci_metrics_inputs.json"
ENTRYPOINTS = (
    "tools/freeze_data.py",
    "tools/train_detector_ranker.py",
    "tools/diagnose_detector.py",
    "tools/sweep_detector.py",
    "tools/tune_precision.py",
    "tools/tune_type_thresholds.py",
    "tools/calibrate_span_confidence.py",
    "tools/evaluate_protocol.py",
    "tools/annotate_evidence.py",
    "tools/check_model_provenance.py",
    "tools/check_access_log.py",
)


def local_import_closure(roots, *, root=ROOT):
    """Include function-local and relative imports; never import product code.

    This is a conservative production source closure, not a claim that every
    optional backend executes during lexical development metrics.
    """
    root = Path(root)
    seen, todo = set(), list(roots)
    while todo:
        relative = todo.pop()
        if relative in seen:
            continue
        path = root / relative
        if not path.is_file():
            raise ValueError("missing production input/import: " + relative)
        seen.add(relative)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    parts = relative[:-3].split("/")[:-node.level]
                    module = ".".join([*parts, module]).rstrip(".")
                names = [module, *(module + "." + n.name for n in node.names)]
            for name in names:
                if not name.startswith(("tools.", "spanver.")):
                    continue
                base = name.replace(".", "/")
                for candidate in (base + ".py", base + "/__init__.py"):
                    if (root / candidate).is_file() and candidate not in seen:
                        todo.append(candidate)
    return sorted(seen)


def production_manifest(*, root=ROOT):
    tree = ast.parse((Path(root) / "tools/build_package.py").read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "PRODUCTION_MANIFEST" for t in n.targets))
    return ["spanver/" + name for name in ast.literal_eval(node.value)]


def expected_paths(*, root=ROOT):
    root = Path(root)
    data = json.loads((root / INPUTS).read_text(encoding="utf-8"))
    if data["entrypoints"] != list(ENTRYPOINTS):
        raise ValueError("metrics entrypoint command closure changed without review")
    manifest = production_manifest(root=root)
    python_roots = [*ENTRYPOINTS, *(p for p in manifest if p.endswith(".py"))]
    python = local_import_closure(python_roots, root=root)
    if python != data["python_import_closure"]:
        raise ValueError("production/development import closure changed; review exact metrics paths")
    if sorted(p for p in manifest if not p.endswith(".py")) != data["production_runtime_assets"]:
        raise ValueError("production runtime asset manifest changed")
    external = data["non_python_inputs"]
    if len({item["path"] for item in external}) != len(external) or any(not item.get("read_by") for item in external):
        raise ValueError("each non-Python input needs an explicit read/command edge")
    # Existence is sufficient here: NEVER hash/read raw train/val/held payloads.
    paths = sorted({*python, *data["production_runtime_assets"], *(i["path"] for i in external),
                    ".github/workflows/metrics.yml", "tools/ci_metrics_policy.py", INPUTS,
                    "tools/build_package.py"})
    optional = {item["path"] for item in external if item.get("may_be_absent") is True}
    if any(not (root / p).is_file() for p in paths if p not in optional):
        raise ValueError("metrics input path absent")
    if any(p.startswith(("tests/", "docs/")) or "/v7_" in p for p in paths):
        raise ValueError("docs/tests/V7 research cannot route into automatic VAL metrics")
    if data["automatic_pull_request_paths"] != paths:
        raise ValueError("published metrics path allowlist differs from actual reviewed closure")
    return paths


def affects_development(paths, *, root=ROOT):
    allowed = set(expected_paths(root=root))
    # Every path is literal, not a broad spanver/** / data/** / tools/** guess.
    return bool(set(paths) & allowed)


def held_requested(event_name, mode, reason):
    """Model the actual triggering event (including a reusable manual caller).

    workflow_call preserves its caller's real event. A manual evaluate.yml
    caller stays supported; PR/push/scheduled callers cannot become manual.
    This routing predicate is NOT itself protected data authorization.
    """
    if event_name != "workflow_dispatch" or mode not in {"quality", "data-freeze"}:
        return False
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("protected manual mode requires a nonempty explicit reason")
    return True
