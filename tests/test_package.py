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
