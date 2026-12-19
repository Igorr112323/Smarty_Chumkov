import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from build_package import build

ROOT = Path(__file__).resolve().parent.parent


def test_package_is_reproducible_and_matches_record(tmp_path):
    target = build(tmp_path)
    data = json.loads((tmp_path / "package.json").read_text(encoding="utf-8"))
    assert data["under_limit"], data["bytes"]
    record = (ROOT / "package.sha256").read_text(encoding="utf-8").split()[0]
    assert data["sha256"] == record, "пакет в репозитории устарел: пересоберите python tools/build_package.py"
    assert target.exists()


def test_package_two_directories_same_bytes_and_no_pin_rewrite(tmp_path):
    import hashlib
    import zipfile

    pin_before = (ROOT / "package.sha256").read_bytes()
    first = build(tmp_path / "first")
    second = build(tmp_path / "second")
    assert first.read_bytes() == second.read_bytes()
    assert (ROOT / "package.sha256").read_bytes() == pin_before
    assert first.stat().st_size <= 600000
    with zipfile.ZipFile(first) as archive:
        assert archive.testzip() is None
        assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in archive.infolist())
        assert all(info.create_system == 3 for info in archive.infolist())
    assert hashlib.sha256(first.read_bytes()).hexdigest() == json.loads((tmp_path / "first/package.json").read_text())["sha256"]


def test_production_manifest_preserves_runtime_closure_and_excludes_research(tmp_path):
    import ast
    import zipfile
    from build_package import PRODUCTION_MANIFEST

    names = set(PRODUCTION_MANIFEST)
    assert {'__main__.py', 'api.py', 'cli.py', 'module.py', 'model_features.py',
            'model_score.py', 'model_head.json', 'ranker_weights.json'} <= names
    assert len(names) == len(PRODUCTION_MANIFEST)
    assert not any(Path(name).name.startswith('v7_') for name in names)
    # Static imports, including optional/model paths, must close inside delivery.
    for name in names:
        if not name.endswith('.py'):
            continue
        package = ('spanver', *Path(name).parts[:-1])
        for node in ast.walk(ast.parse((ROOT / 'spanver' / name).read_text())):
            if not isinstance(node, ast.ImportFrom) or not node.level:
                continue
            base = package[:len(package) - node.level + 1]
            modules = [(*base, *node.module.split('.'))] if node.module else [(*base, a.name) for a in node.names]
            for module in modules:
                path = Path(*module[1:])
                for dependency in (path.with_suffix('.py'), path / '__init__.py'):
                    if (ROOT / 'spanver' / dependency).is_file():
                        assert dependency.as_posix() in names
    target = build(tmp_path)
    with zipfile.ZipFile(target) as current:
        assert current.namelist() == ['spanver/' + n for n in PRODUCTION_MANIFEST] + ['README.txt']
        assert not any(Path(n).name.startswith('v7_') for n in current.namelist())
        assert all(current.read('spanver/' + n) == (ROOT / 'spanver' / n).read_bytes() for n in names)
