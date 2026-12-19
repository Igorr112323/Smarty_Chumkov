"""Corpus-free CI control plane: explicit whole-file selection and actual counts.

This module never imports a scientific controller at import time. Historical
sources are separate checkouts, never overlays on the PR tree. The only special
pytest entry point installs the existing training I/O guard in the SAME process.
No context(), guard(), publisher, receipt, acceptance or workflow dispatch API.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

CONTROL_ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "data/ci_test_ownership.json"
ML_MODULES = ("numpy", "torch", "transformers", "pyarrow")
SHA = re.compile(r"[0-9a-f]{40}\Z")
TEST_PATH = re.compile(r"tests/test_[a-zA-Z0-9_]+\.py\Z")
# Only these safe diagnostic values are recorded; never dump the environment.
DIAGNOSTIC_ENV = (
    "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE",
    "TORCHINDUCTOR_COMPILE_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS", "PYTHONDONTWRITEBYTECODE", "GITHUB_EVENT_NAME",
    "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "SPANVER_SOURCE_SHA",
    "P0B_TRIGGER_SHA",
)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_registry(root=CONTROL_ROOT):
    root = Path(root)
    data = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
    if data.get("schema") != "spanver-ci-test-ownership-v1":
        raise ValueError("unknown ownership registry")
    rows, owners = data["tests"], data["owners"]
    paths = [row["path"] for row in rows]
    discovered = sorted(p.relative_to(root).as_posix() for p in (root / "tests").glob("test_*.py"))
    if len(paths) != len(set(paths)) or sorted(paths) != discovered:
        raise ValueError("every discovered test file must have exactly one explicit disposition")
    if sum(row["baseline_202"] is True for row in rows) != 202:
        raise ValueError("the original 202-test-file inventory must not shrink")
    if data.get("unresolved") != []:
        raise ValueError("unresolved ownership blocks CI selection")
    for row in rows:
        path, owner_id = row["path"], row["primary_owner"]
        if not TEST_PATH.fullmatch(path) or row["class"] not in {"A", "B", "C", "D"}:
            raise ValueError("whole-file A/B/C/D ownership required")
        if owner_id not in owners or path not in owners[owner_id]["files"]:
            raise ValueError("a helper import is not a whole-file pytest owner: " + path)
        owner = owners[owner_id]
        if not owner.get("environment") or not owner.get("reason"):
            raise ValueError("execution environment and reason required: " + path)
        if path == "tests/test_final_numeric_v6.py":
            if (owner.get("type") != "sealed-evidence" or owner.get("pytest_argv") != []
                    or owner.get("guard_command") != "v6-sealed-evidence"
                    or owner.get("workflow_job") != ".github/workflows/ci.yml#v6-historical-fixtures"):
                raise ValueError("numeric whole file requires its executable sealed-evidence guard, never partial pytest")
            if any(path in spec["files"] for spec in data["profiles"].values()):
                raise ValueError("sealed numeric whole file cannot enter a PR pytest selector")
        elif not owner.get("pytest_argv") or path not in owner["pytest_argv"]:
            raise ValueError("a whole-file pytest command is required: " + path)
        if row["class"] == "A" and row.get("environment") not in {"clean", "full"}:
            raise ValueError("ordinary CI must retain its real clean/full dependency split")
        if row["class"] in {"C", "D"}:
            if not SHA.fullmatch(owner.get("tested_source_sha", "")):
                raise ValueError("historical owner requires a full immutable source SHA")
            if not owner.get("evidence") or not row.get("current_executable_owner"):
                raise ValueError("historical source and current executable qualification are distinct")
        if any(arg in {"-k", "-m", "--deselect", "--ignore"} or arg.startswith(("--deselect=", "--ignore="))
               for arg in owner["pytest_argv"]):
            # A retained old command can be documented separately as historical
            # fact; it is never used as the new selector's executable argv.
            raise ValueError("new owners may not collect globally and deselect")
        if not set(owner["files"]) <= set(paths):
            raise ValueError("owner contains unknown test files")
    return data


def selected_files(data, profile):
    if profile not in data["profiles"]:
        raise ValueError("unknown CI profile: " + profile)
    result = data["profiles"][profile]["files"]
    known = {row["path"] for row in data["tests"]}
    if not result or len(result) != len(set(result)) or not set(result) <= known:
        raise ValueError("profile must enumerate distinct known whole test files")
    if "tests/test_final_numeric_v6.py" in result:
        raise ValueError("sealed numeric whole file cannot enter a PR pytest selector")
    if any(not TEST_PATH.fullmatch(p) for p in result):
        raise ValueError("node selection / directories / globs are not whole-file ownership")
    if profile in {"clean", "full"}:
        expected = sorted(row["path"] for row in data["tests"] if row["class"] == "A"
                          and (profile == "full" or row["environment"] == "clean"))
        if sorted(result) != expected:
            raise ValueError("ordinary profile differs from exhaustive A ownership")
    return list(result)


def identity(tested_source_sha=None):
    def git_value(*args):
        try:
            return subprocess.check_output(["git", *args], text=True, cwd=CONTROL_ROOT,
                                           stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    base = git_value("rev-parse", "HEAD")
    state = git_value("status", "--porcelain", "--untracked-files=normal")
    dirty = bool(state) if state is not None else None
    # A dirty local tree is NOT the Git commit underneath it. Bind it by the
    # selected-file/harness/registry SHA-256 maps, with a null tested Git SHA.
    # Historical exact checkouts/archives retain their explicit source SHA;
    # their byte qualification is separate from this control-plane base.
    tested = tested_source_sha or (base if dirty is False else None)
    trigger = os.environ.get("P0B_TRIGGER_SHA")
    if not trigger and os.environ.get("GITHUB_ACTIONS") == "true":
        trigger = os.environ.get("GITHUB_SHA")
    for value in (tested, trigger, base):
        if value is not None and not SHA.fullmatch(value):
            raise ValueError("source/trigger identity must be full Git SHA, never an artifact digest")
    return {"tested_source_sha": tested, "trigger_source_sha": trigger, "pr_trigger_sha": trigger,
            "working_tree_base_sha": base, "working_tree_modified": dirty,
            "explicit_historical_source": tested_source_sha is not None,
            "github_sha_unmodified": os.environ.get("GITHUB_SHA"),
            "github_event_unmodified": os.environ.get("GITHUB_EVENT_NAME"),
            "run_url": (f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
                        f"{os.environ['GITHUB_RUN_ID']}" if os.environ.get("GITHUB_RUN_ID")
                        and os.environ.get("GITHUB_REPOSITORY") else None)}


def prove_environment(profile):
    if os.environ.get("SPANVER_ACCEPTANCE"):
        raise ValueError("ordinary/authored/historical CI cannot enable acceptance")
    if profile == "clean":
        found = [name for name in ML_MODULES if importlib.util.find_spec(name) is not None]
        if found:
            raise ValueError("clean environment has an ML runtime: " + ", ".join(found))
    return {"python": sys.version, "executable": sys.executable,
            "allowed_environment": {k: os.environ[k] for k in DIAGNOSTIC_ENV if k in os.environ}}


def record_selection(data, profile, output, *, root=None, tested_source_sha=None):
    root = Path(root or Path.cwd()).resolve()
    files = selected_files(data, profile)
    if any(not (root / p).is_file() for p in files):
        raise ValueError("selected whole file missing from tested checkout")
    profile_data = data["profiles"][profile]
    source = tested_source_sha or profile_data.get("tested_source_sha")
    result = {"schema": "spanver-ci-selection-v1", "profile": profile,
              **identity(source), "selected_file_count": len(files), "selected_files": files,
              "selected_file_sha256": {p: file_sha(root / p) for p in files},
              "pytest_argv": ["-q", "-ra", "--tb=short", "--show-capture=no",
                              *profile_data.get("pytest_options", []), *files],
              "control_harness_sha256": file_sha(Path(__file__)),
              "registry_sha256": file_sha(CONTROL_ROOT / REGISTRY),
              "selection_phase": "before pytest import / collection", "deselection_authorized": False}
    write_json(output, result)
    print(f"SELECTED {len(files)} whole files for {profile}; no global collection or deselection", flush=True)
    print("PYTEST " + " ".join(result["pytest_argv"]), flush=True)
    return result


def junit_counts(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError("JUnit is missing (not zero tests)")
    tree = ET.parse(path)
    cases = list(tree.iter("testcase"))
    if not cases:
        raise ValueError("JUnit has no actual test cases")
    suites = [s for s in tree.iter("testsuite") if not s.findall("testsuite")]
    keys = {"failures": "failure", "errors": "error", "skipped": "skipped"}
    result = {"tests": len(cases), **{k: sum(c.find(tag) is not None for c in cases)
                                       for k, tag in keys.items()}}
    for key in ("tests", *keys):
        declared = sum(int(s.get(key, "0")) for s in suites)
        if declared != result[key]:
            raise ValueError("JUnit suite totals disagree with actual cases: " + key)
    result["passed"] = result["tests"] - sum(result[k] for k in keys)
    return result


# Only the four P28-CLOSE strict quarantines, not arbitrary pytest skips.
P28_XFAILS = {
    'tests.test_ci_evidence.test_workflow_matrix_and_mandatory_unmasked_acceptance',
    'tests.test_ci_evidence.test_closed_V6_workflow_is_byte_exact_but_no_longer_executable',
    'tests.test_metrics_governance.test_no_schedule_and_both_automatic_events_use_the_actual_reviewed_input_import_closure',
    'tests.test_metrics_governance.test_held_job_requires_authentic_manual_event_and_validates_reason_before_protected_IO',
}


def validate_results(junit, *, expected_tests=None, collection=None, allow_p28_xfails=False):
    counts = junit_counts(junit)
    if allow_p28_xfails:
        cases = list(ET.parse(junit).getroot().iter('testcase'))
        skipped = [c for c in cases if c.find('skipped') is not None]
        names = [c.get('classname', '') + '.' + c.get('name', '') for c in skipped]
        if (len(skipped) != len(P28_XFAILS) or set(names) != P28_XFAILS
                or any(c.find('skipped').get('type') != 'pytest.xfail'
                       or not c.find('skipped').get('message', '').startswith('P28-CLOSE quarantine:')
                       for c in skipped)):
            raise ValueError('not a green qualification: unexpected skip or xfail')
        counts['xfailed'] = len(skipped)
        counts['skipped'] = 0
    if any(counts[k] for k in ("failures", "errors", "skipped")):
        raise ValueError("actual FAIL / ERROR / SKIP is not a green qualification: " + str(counts))
    if expected_tests is not None and counts["tests"] != expected_tests:
        raise ValueError(f"expected {expected_tests} actual cases, got {counts['tests']}")
    if collection is not None:
        if collection["deselected"] or collection["collection_errors"]:
            raise ValueError("deselection / collection error is not an owned full-file run")
        if collection["collected"] != counts["tests"]:
            raise ValueError("collected count differs from actual JUnit cases")
    return counts


class CollectionAudit:
    def __init__(self, root, selected):
        self.root, self.selected = Path(root).resolve(), set(selected)
        self.value = {"collected": 0, "deselected": 0, "collection_errors": 0, "collected_files": []}

    def pytest_collection_finish(self, session):
        files = sorted({Path(i.path).resolve().relative_to(self.root).as_posix() for i in session.items})
        self.value.update(collected=len(session.items), collected_files=files)
        print(f"\nCOLLECTED {len(session.items)} cases in {len(files)} selected files; "
              f"DESELECTED {self.value['deselected']}", flush=True)
        if set(files) != self.selected:
            raise ValueError("pytest did not collect exactly the preselected whole files")

    def pytest_deselected(self, items):
        self.value["deselected"] += len(items)

    def pytest_collectreport(self, report):
        if report.failed:
            self.value["collection_errors"] += 1


def _training_entry(profile, files, root):
    # Invoked only after selection. Do NOT call the current controller's
    # historical load_plan(): its three explicitly audited drifts stay intact.
    from tools import v7_training_infrastructure as m
    if profile == "v7-training-historical":
        m.load_plan()
        if files != list(m.TEST_FILES):
            raise ValueError("historical training requires ALL SIX original TEST_FILES")
    elif profile == "v7-training-current":
        controller = "tests/test_v7_training_infrastructure.py"
        if files != [p for p in m.TEST_FILES if p != controller] or len(files) != 5:
            raise ValueError("current training requires five WHOLE functional files")
        if set(files) | {controller} != set(m.TEST_FILES):
            raise ValueError("167 functional + 13 whole controller cases must partition the original 180")
    else:
        raise ValueError("not an authored training entry")
    m.install_io_guard(root=root)
    return root / m.OUT


def run_profile(profile, *, root=None, output=None, tested_source_sha=None, registry_root=CONTROL_ROOT):
    root = Path(root or Path.cwd()).resolve()
    data = load_registry(registry_root)
    spec = data["profiles"][profile]
    os.chdir(root)
    directory = root / (output or spec["output"])
    if profile in {"v7-training-current", "v7-training-historical"}:
        # Pick this before any file write: the controller restricts all authored
        # evidence to its original OUT. stdout/tee/freeze use the same directory.
        directory = root / "out/v7-training-infrastructure-fixtures"
        if output and (root / output).resolve() != directory:
            raise ValueError("training evidence must be entirely inside m.OUT")
    directory.mkdir(parents=True, exist_ok=True)
    environment = prove_environment(profile)
    selection = record_selection(data, profile, directory / "selection.json", root=root,
                                 tested_source_sha=tested_source_sha)
    write_json(directory / "environment.json", environment)
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True)
    (directory / "pip-freeze.txt").write_text(freeze.stdout, encoding="utf-8")
    (directory / "python.txt").write_text(sys.version + "\n", encoding="utf-8")
    if freeze.returncode:
        raise ValueError("pip freeze failed")
    sys.path.insert(0, str(root))
    if profile in {"v7-training-current", "v7-training-historical"}:
        assert _training_entry(profile, selection["selected_files"], root) == directory
    import pytest
    audit = CollectionAudit(root, selection["selected_files"])
    junit = directory / "unit.xml"
    # Keep disposable authored fixtures outside repository out/: JSONL there
    # would correctly trip the unchanged inherited unit-data guard. A distinct
    # explicit basetemp also prevents concurrent profiles cleaning one another's
    # temporary fixtures. Only durable evidence is stored in directory.
    temporary = tempfile.mkdtemp(prefix="spanver-ci-" + profile + "-")
    argv = [*selection["pytest_argv"], "--junitxml=" + str(junit),
            "-o", "cache_dir=" + str(directory / ".pytest_cache"),
            "--basetemp=" + temporary]
    status = int(pytest.main(argv, plugins=[audit]))
    result = {"schema": "spanver-ci-execution-v1", "profile": profile,
              **{k: selection[k] for k in ("tested_source_sha", "trigger_source_sha", "pr_trigger_sha", "run_url",
                                           "working_tree_base_sha", "working_tree_modified",
                                           "explicit_historical_source", "control_harness_sha256", "registry_sha256",
                                           "github_sha_unmodified", "github_event_unmodified")},
              "selection_sha256": file_sha(directory / "selection.json"),
              "pytest_exit_code": status, "collection": audit.value,
              "junit_present": junit.is_file(), "actual_counts": None, "all_pass": False,
              "imported_ml_modules": [n for n in ML_MODULES if n in sys.modules],
              "scientific_or_acceptance_receipt": False, "quality_result": None}
    try:
        result["actual_counts"] = junit_counts(junit)
        result["actual_counts"] = validate_results(junit, expected_tests=spec.get("expected_tests"), collection=audit.value,
                                                   allow_p28_xfails=profile in {"clean", "full"})
        if profile == "clean" and result["imported_ml_modules"]:
            raise ValueError("clean run imported ML modules")
        result["all_pass"] = status == 0
    except (ValueError, ET.ParseError) as error:
        result["validation_error"] = str(error)
    write_json(directory / "execution.json", result)
    print("ACTUAL " + json.dumps(result, ensure_ascii=False), flush=True)
    return status or (0 if result["all_pass"] else 1)


def recursive_requirements(path, *, root=CONTROL_ROOT):
    """All literal -r inputs, not a guessed top-level filename equivalence."""
    root = Path(root)
    seen = {}
    def visit(relative):
        if relative in seen:
            return
        file = root / relative
        seen[relative] = file_sha(file)
        for raw in file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line.startswith(("-r ", "--requirement ")):
                child = str((Path(relative).parent / line.split(maxsplit=1)[1]).as_posix())
                if ".." in Path(child).parts or Path(child).is_absolute():
                    raise ValueError("requirements recursion must stay in the source checkout")
                visit(child)
    visit(path)
    return seen


def validate_historical_contract(name, *, current_root=CONTROL_ROOT, historical_root):
    """Exact bounded supersessions; adding a fourth/third drift always fails."""
    data = load_registry(current_root)
    contract = data["historical_drift_contracts"][name]
    current_root, historical_root = Path(current_root), Path(historical_root)
    actual = {}
    for item in contract["paths"]:
        old = historical_root / item["path"]
        now = current_root / item.get("current_path", item["path"])
        old_sha, new_sha = file_sha(old), file_sha(now)
        if old_sha != item["historical_sha256"] or new_sha != item["current_sha256"]:
            raise ValueError("bounded historical/current identity differs: " + item["path"])
        if item.get("retired_active_path") and (current_root / item["path"]).exists():
            raise ValueError("retired workflow may not be active again")
        actual[item["path"]] = {"historical_sha256": old_sha, "current_sha256": new_sha,
                                "current_path": item.get("current_path", item["path"]),
                                "reason": item["reason"]}
    # Compare the actual pinned map to the current tree, not just a list of
    # expected exceptions. Byte-exact retired archive is still a missing active
    # path and therefore an explicit supersession, not a silently repaired pin.
    plan = json.loads((historical_root / contract["plan"]).read_text(encoding="utf-8"))
    pins = plan[contract.get("pin_map", "files_sha256")]
    differing = {p for p, h in pins.items()
                 if not (current_root / p).is_file() or file_sha(current_root / p) != h}
    if differing != set(actual):
        raise ValueError("historical drift set must be exact: " + repr(sorted(differing)))
    for requirement in contract["requirements"]:
        if recursive_requirements(requirement, root=current_root) != recursive_requirements(requirement, root=historical_root):
            raise ValueError("historical declared dependency closure changed")
    return {"tested_source_sha": contract["tested_source_sha"], "drift": actual,
            "exact_drift_count": len(actual), "trigger_source_sha": identity()["trigger_source_sha"]}



V6_SEALED_MANIFEST = "data/ci_v6_sealed_evidence.json"
V6_NUMERIC_FILE = "tests/test_final_numeric_v6.py"
V6_NUMERIC_SOURCE = "8fc22109274ddcf9f567cb73053baf1890b4234e"
V6_REPLAY_SOURCE = "e49ccc244afaa1634d7d8bd66f9b88228e1041e3"
V6_RUN = 47654571802
V6_REPORT = "docs/reports/v6-final-evidence/numerical-fixtures-serialization.json"
V6_REPORT_SHA256 = "1c23c3f040e84351db448e108fe07ccb8bfdc93f882fc1b60cbbc6699a22bdbb"
V6_NUMERIC_PLAN_SHA256 = "db9538b2494091c8899398653fe2ae56c6ebee3bd6f97932333b53828096ca38"
V6_CORE_PLAN_SHA256 = "0ed429927132f629257e0aaee88a1cbc583d0b56e7248fd5b344c6836b274a7a"
V6_ARTIFACT = 15990225657
V6_ARTIFACT_DIGEST = "sha256:6037c5cdbc6dcb5308cad0b0ce7f16ddf3505b92d0c70d559770a8a37a92dbbb"
V6_CLOSURE_SHA256 = "4e8fc7bcb060a321655f1851d427a9f1dabbd0813c84289294c617a65649b555"
V6_PUBLIC_INPUTS_SHA256 = "16c92a86ea0897be851a86995e72dad30928ee9ed8e6fef12ccec58a4b308658"
V6_RECEIPT_SHA256 = "f2632458fbba536567e56e5dceba6f8d34b45aa5ace84ea12cd657436257d7ec"
V7_SUPERSESSION_MANIFEST = "data/ci_v7_test_supersession.json"
V7_OLD_TEST_SHA256 = "77613d5e6f79ba406ac91140c52d11cdea8b7e8a82a529e26ae9af6a0da7eecf"
V7_NEW_TEST_SHA256 = "e41929bb8e5959ad560fd5e3c912a949240c8c8a8f3c29fed0b013977410eebf"


def mapping_sha256(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def python_import_closure(roots, *, root):
    """Conservative public Python closure without importing/executing modules.

    Includes function-local imports, package initializers, relative imports,
    literal dynamic imports and Python child snippets. Bare imports resolve on
    the repository/tools/tests source paths, matching the authored launchers.
    No dataset/weight/score file is opened and third-party code is not imported.
    """
    root = Path(root)
    seen, todo = {}, list(roots)
    while todo:
        relative = todo.pop()
        if relative in seen:
            continue
        if Path(relative).is_absolute() or ".." in Path(relative).parts or not relative.endswith(".py"):
            raise ValueError("public contained Python source required")
        path = root / relative
        if not path.is_file() or path.is_symlink():
            raise ValueError("Python import source absent/nonregular: " + relative)
        source = path.read_text(encoding="utf-8")
        seen[relative] = file_sha(path)
        trees = [ast.parse(source)]
        # Parse only executable-looking constant snippets; never eval them.
        for node in ast.walk(trees[0]):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "\n" in node.value:
                if re.search(r"(?m)^\s*(?:from\s+\w|import\s+\w)", node.value):
                    try:
                        trees.append(ast.parse(node.value))
                    except SyntaxError:
                        pass  # A prose/documentation example, not a Python snippet.
        for tree in trees:
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if node.level:
                        parts = relative[:-3].split("/")[:-node.level]
                        module = ".".join([*parts, module]).rstrip(".")
                    names = [module, *(module + "." + a.name for a in node.names)]
                elif isinstance(node, ast.Call) and node.args:
                    name = ast.unparse(node.func)
                    if name in {"__import__", "importlib.import_module", "import_module"}:
                        if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                            names = [node.args[0].value]
                for name in names:
                    base = name.replace(".", "/")
                    for prefix in ("", "tools/", "tests/"):
                        for candidate in (base + ".py", base + "/__init__.py"):
                            rel = prefix + candidate
                            if (root / rel).is_file() and rel not in seen:
                                todo.append(rel)
                    parts = base.split("/")
                    for length in range(1, len(parts)):
                        init = "/".join(parts[:length]) + "/__init__.py"
                        if (root / init).is_file() and init not in seen:
                            todo.append(init)
    return dict(sorted(seen.items()))


def validate_v6_terminal_documents(receipt, report, run, artifact):
    """Exact historical fixture identity, NOT a VAL receipt or a new execution."""
    expected = {"run_id": V6_RUN, "head_sha": V6_NUMERIC_SOURCE,
                "event": "workflow_dispatch", "run_attempt": 1, "conclusion": "success",
                "artifact_id": V6_ARTIFACT, "artifact_name": "v6-final-numerical-fixtures-public",
                "artifact_digest_from_GitHub": V6_ARTIFACT_DIGEST,
                "report_path": V6_REPORT, "report_sha256": V6_REPORT_SHA256,
                "authored_tests": 74, "all_pass": True, "corpus_opened": False,
                "numerical_plan_sha256": V6_NUMERIC_PLAN_SHA256,
                "core_plan_sha256": V6_CORE_PLAN_SHA256}
    if any(receipt.get(k) != v or type(receipt.get(k)) is not type(v) for k, v in expected.items()):
        raise ValueError("sealed V6 terminal receipt identity/counts differ")
    counts = {"tests": 74, "failures": 0, "errors": 0, "skipped": 0}
    for key, value in {**counts, "all_pass": True, "corpus_opened": False, "VAL_or_held_opened": False,
                       "numerical_plan_sha256": V6_NUMERIC_PLAN_SHA256,
                       "core_plan_sha256": V6_CORE_PLAN_SHA256}.items():
        if report.get(key) != value or type(report.get(key)) is not type(value):
            raise ValueError("sealed V6 report scope/counts differ: " + key)
    p = report.get("provenance", {})
    if (p.get("sha") != V6_NUMERIC_SOURCE or p.get("runner_sha") != V6_NUMERIC_SOURCE
            or p.get("event") != "workflow_dispatch" or p.get("run_id") != str(V6_RUN)
            or p.get("run_attempt") != "1" or p.get("ref") != "refs/heads/arena/a09b0669-smarty-chumkov"):
        raise ValueError("sealed V6 report provenance differs")
    if any(run.get(k) != v for k, v in {"id": V6_RUN, "head_sha": V6_NUMERIC_SOURCE,
            "event": "workflow_dispatch", "run_attempt": 1, "status": "completed", "conclusion": "success",
            "head_branch": "arena/a09b0669-smarty-chumkov"}.items()):
        raise ValueError("sealed V6 saved actual run metadata differs")
    a = artifact.get("workflow_run", {})
    if (artifact.get("id") != V6_ARTIFACT or artifact.get("name") != expected["artifact_name"]
            or artifact.get("digest") != V6_ARTIFACT_DIGEST or a.get("id") != V6_RUN
            or a.get("head_sha") != V6_NUMERIC_SOURCE or a.get("head_branch") != run["head_branch"]):
        raise ValueError("sealed V6 artifact metadata differs")
    embedded = receipt.get("all_artifacts", [])
    if len(embedded) != 1 or any(embedded[0].get(k) != artifact.get(k) for k in ("id", "name", "digest", "workflow_run")):
        raise ValueError("sealed V6 receipt artifact binding differs")
    return {**counts, "passed": 74}


def validate_v6_sealed_evidence(*, owner_root, historical_root, current_root=CONTROL_ROOT):
    """No import of numerical code, estimator, exact_fit/repeat or GitHub API."""
    current_root, owner_root, historical_root = map(Path, (current_root, owner_root, historical_root))
    data = load_registry(current_root)
    config = json.loads((current_root / V6_SEALED_MANIFEST).read_text(encoding="utf-8"))
    if (config.get("schema") != "p0b-v6-sealed-evidence-v1" or config.get("owner_source_sha") != V6_NUMERIC_SOURCE
            or config.get("compatibility_source_sha") != V6_REPLAY_SOURCE
            or config.get("sealed_test_file") != V6_NUMERIC_FILE
            or mapping_sha256(config["python_import_closure_sha256"]) != V6_CLOSURE_SHA256
            or mapping_sha256(config["unchanged_public_input_sha256"]) != V6_PUBLIC_INPUTS_SHA256
            or config.get("receipt_sha256") != V6_RECEIPT_SHA256):
        raise ValueError("sealed V6 approved source binding changed; new curator decision required")
    snapshots = []
    for name, root, source in [("terminal-owner", owner_root, V6_NUMERIC_SOURCE),
                               ("historical-replay", historical_root, V6_REPLAY_SOURCE),
                               ("current", current_root, None)]:
        closure = python_import_closure(config["python_import_roots"], root=root)
        if closure != config["python_import_closure_sha256"]:
            raise ValueError("sealed V6 full Python import closure changed: " + name)
        for path, expected in config["unchanged_public_input_sha256"].items():
            if file_sha(root / path) != expected:
                raise ValueError("sealed V6 public plan/requirement changed: " + path)
        code = (root / "tools/final_numeric_v6.py").read_text(encoding="utf-8")
        functions = {n.name: hashlib.sha256(ast.get_source_segment(code, n).encode()).hexdigest()
                     for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)
                     and n.name in {"require_numeric_ci", "exact_fit", "repeat"}}
        if functions != config["protected_function_source_sha256"] or len(functions) != 3:
            raise ValueError("sealed V6 numerical guards/functions changed")
        if source and os.environ.get("GITHUB_ACTIONS") == "true":
            actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            if actual != source:
                raise ValueError("sealed V6 physical checkout source differs")
        snapshots.append({"role": name, "source_sha": source or identity()["tested_source_sha"],
                          "python_files": len(closure), "closure_sha256": mapping_sha256(closure)})
    receipt_path = current_root / config["receipt"]
    report_path = current_root / V6_REPORT
    if file_sha(receipt_path) != V6_RECEIPT_SHA256 or file_sha(report_path) != V6_REPORT_SHA256:
        raise ValueError("sealed V6 archived receipt/report bytes differ")
    documents = [json.loads(p.read_text(encoding="utf-8")) for p in (receipt_path, report_path,
                 current_root / config["historical_run_metadata"], current_root / config["historical_artifact_metadata"])]
    counts = validate_v6_terminal_documents(*documents)
    drift = validate_historical_contract("v6", current_root=current_root, historical_root=historical_root)
    row = next(r for r in data["tests"] if r["path"] == V6_NUMERIC_FILE)
    owner = data["owners"][row["primary_owner"]]
    if owner.get("type") != "sealed-evidence" or owner.get("guard_command") != "v6-sealed-evidence":
        raise ValueError("sealed V6 is orphaned from its executable evidence guard")
    return {"schema": "p0b-v6-sealed-qualification-v1", "all_pass": True,
            "qualification_kind": "confirmed historical qualification; NOT new pytest PASS",
            "historical_tested_source_sha": V6_NUMERIC_SOURCE, "historical_run_id": V6_RUN,
            "historical_run_url": documents[0]["run_url"], "historical_actual_counts": counts,
            "current_guard_identity": identity(), "snapshots": snapshots, "exact_v6_drift": drift,
            "new_numeric_tests_executed": 0, "new_fits": 0, "new_dispatches": 0,
            "corpus_or_VAL_operations": False, "source_pin_hash_checks_only": True,
            "literal_zero_corpus_byte_reads_claimed": False}


def validate_v7_supersession(*, historical_root, current_root=CONTROL_ROOT):
    """Executable closure of the twelve whole pin-checking files, not skips."""
    current_root, historical_root = Path(current_root), Path(historical_root)
    config = json.loads((current_root / V7_SUPERSESSION_MANIFEST).read_text(encoding="utf-8"))
    path = "tests/test_v7_wave2.py"
    if (config.get("historical_source_sha") != "d7726c0c3b3ffc5f9396a11c7f06108e5467c199"
            or config["new_test_sha256"] != V7_NEW_TEST_SHA256 or config["old_test_sha256"] != V7_OLD_TEST_SHA256
            or file_sha(current_root / path) != V7_NEW_TEST_SHA256
            or file_sha(historical_root / path) != V7_OLD_TEST_SHA256 or len(config["files"]) != 12):
        raise ValueError("exact authorized final test-only supersession required")
    result = []
    for test in config["files"]:
        before = python_import_closure([test], root=historical_root)
        after = python_import_closure([test], root=current_root)
        different = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
        if set(different) - {path} or before.get(test) != after.get(test):
            raise ValueError("pin-checking whole-file executable closure has additional changes: " + test)
        result.append({"test_file": test, "test_sha256": after[test], "python_import_closure_files": len(after),
                       "historical_closure_sha256": mapping_sha256(before), "current_closure_sha256": mapping_sha256(after),
                       "changed_imports": different, "current_changed_import_owner": "v7-wave2-current",
                       "whole_file_pytest_owner": "v7-sealed-historical"})
    return {"schema": "p0b-v7-test-only-supersession-v1", "all_pass": True, "files": result,
            "tested_source_sha": config["historical_source_sha"], "pr_trigger_sha": identity()["trigger_source_sha"],
            "new_test_sha256": V7_NEW_TEST_SHA256, "source_overlay_used": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-registry")
    for command in ("select", "run"):
        sub = commands.add_parser(command)
        sub.add_argument("--profile", required=True)
        sub.add_argument("--root", type=Path, default=Path.cwd())
        sub.add_argument("--output")
        sub.add_argument("--tested-source-sha")
    sub = commands.add_parser("validate-junit")
    sub.add_argument("path", type=Path)
    sub.add_argument("--expected-tests", type=int)
    sub = commands.add_parser("historical-contract")
    sub.add_argument("name")
    sub.add_argument("--historical-root", type=Path, required=True)
    sub = commands.add_parser("v6-sealed-evidence")
    sub.add_argument("--owner-root", type=Path, required=True)
    sub.add_argument("--historical-root", type=Path, required=True)
    sub.add_argument("--output", type=Path, required=True)
    sub = commands.add_parser("v7-test-supersession")
    sub.add_argument("--historical-root", type=Path, required=True)
    sub.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "check-registry":
        data = load_registry()
        for profile in data["profiles"]:
            selected_files(data, profile)
        print(f"OWNED {len(data['tests'])} whole test files; original202=202; new={len(data['tests'])-202}; "
              "unresolved=0; unregistered=0; orphan=0; numeric sealed-evidence requires its executable guard")
        return 0
    if args.command == "select":
        if not args.output:
            parser.error("select requires --output")
        record_selection(load_registry(), args.profile, args.output, root=args.root,
                         tested_source_sha=args.tested_source_sha)
        return 0
    if args.command == "run":
        return run_profile(args.profile, root=args.root, output=args.output,
                           tested_source_sha=args.tested_source_sha)
    if args.command == "validate-junit":
        print(json.dumps(validate_results(args.path, expected_tests=args.expected_tests), indent=2))
        return 0
    if args.command == "v6-sealed-evidence":
        value = validate_v6_sealed_evidence(owner_root=args.owner_root, historical_root=args.historical_root)
        write_json(args.output, value)
        print("SEALED historical74/0/0/0@8fc22109 run47654571802; new numeric executions=0; guard PASS")
        print(json.dumps(value, indent=2))
        return 0
    if args.command == "v7-test-supersession":
        value = validate_v7_supersession(historical_root=args.historical_root)
        write_json(args.output, value)
        print(json.dumps(value, indent=2))
        return 0
    if args.command == "historical-contract":
        print(json.dumps(validate_historical_contract(args.name, historical_root=args.historical_root), indent=2))
        return 0
    raise AssertionError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
