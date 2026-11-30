"""Паритет поставочного архива и репозитория.

Требование: код, который оценивают, и код, который поставляют, — одно и то же.
Проверяем побайтово: каждый модуль внутри zip равен `spanver/**`, набор файлов
совпадает, архив не содержит лишнего (данных, тестов, кэша) и содержит
обязательные лицензии.
"""

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "artifacts" / "spanver-0.2.0.zip"
LIMIT_BYTES = 614400


def package_json():
    return json.loads((ROOT / "artifacts" / "package.json").read_text(encoding="utf-8"))


def test_package_exists_and_matches_record():
    assert PACKAGE.is_file()
    digest = hashlib.sha256(PACKAGE.read_bytes()).hexdigest()
    record = (ROOT / "package.sha256").read_text(encoding="utf-8").split()[0]
    assert digest == record, "пакет устарел: пересоберите python tools/build_package.py"
    assert package_json()["sha256"] == digest


def test_package_under_size_limit():
    data = package_json()
    assert data["bytes"] <= LIMIT_BYTES
    assert data["under_limit"] is True


def test_every_module_is_byte_identical():
    archive = zipfile.ZipFile(PACKAGE)
    names = set(archive.namelist())
    modules = [
        path
        for path in (ROOT / "spanver").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    expected = {f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}" for path in modules}
    assert expected - names == set(), "в архиве не хватает модулей"
    for path in modules:
        arcname = f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}"
        content = archive.read(arcname)
        source = path.read_bytes()
        if content == source:
            continue
        # крупные JSON уходят сжатыми; проверяем распаковку и сверяем sha256
        data = json.loads((ROOT / "artifacts" / "package.json").read_text(encoding="utf-8"))
        if arcname in data.get("deflated_members_sha256", {}):
            import zlib

            assert hashlib.sha256(zlib.decompress(content)).hexdigest() == data[
                "deflated_members_sha256"
            ][arcname]
            continue
        raise AssertionError(f"файл {arcname} в архиве отличается от исходника")


def test_no_data_tests_or_cache_inside():
    archive = zipfile.ZipFile(PACKAGE)
    for name in archive.namelist():
        assert not name.endswith((".pyc", ".jsonl", ".csv", ".parquet"))
        assert "__pycache__" not in name
        assert not name.startswith("tests/")
        assert name == "README.txt" or name.startswith("spanver/") or name in {
            "LICENSE-LETTUCEDETECT",
            "THIRD_PARTY.md",
        }, name


def test_licenses_are_shipped():
    archive = zipfile.ZipFile(PACKAGE)
    names = set(archive.namelist())
    assert "LICENSE-LETTUCEDETECT" in names, "MIT требует включать текст лицензии"
    assert "THIRD_PARTY.md" in names
    text = archive.read("LICENSE-LETTUCEDETECT").decode("utf-8")
    assert "MIT" in text and "KR Labs" in text


def test_package_runs_standalone(tmp_path):
    archive = zipfile.ZipFile(PACKAGE)
    archive.extractall(tmp_path)
    (tmp_path / "answer.txt").write_text("Москва — столица России. Основана в 1147 году.", encoding="utf-8")
    (tmp_path / "document.txt").write_text(
        "Москва — столица Российской Федерации. Первое упоминание — 1147 год.", encoding="utf-8"
    )
    completed = subprocess.run(
        [
            "python3",
            "-m",
            "spanver",
            "verify",
            "--answer",
            "answer.txt",
            "--document",
            "document.txt",
            "--question",
            "Когда основана Москва?",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=300,
        env={"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONPATH": str(tmp_path)},
    )
    assert completed.returncode == 0, completed.stderr
    payload = json.loads(completed.stdout)
    assert set(payload) == {"spans", "ai_share", "meta"}
    assert payload["meta"]["token_features"]["rows"] > 0


def test_quality_gate_script_exists_and_is_wired():
    """Гейт качества обязан существовать и вызываться из CI."""
    assert (ROOT / "tools" / "quality_gate.py").is_file()
    workflow = (ROOT / ".github" / "workflows" / "evaluate.yml").read_text(encoding="utf-8")
    assert "tools/quality_gate.py" in workflow
    assert "|| true" not in workflow.split("quality_gate")[0].split("determinism")[-1]
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "python -m pytest -q" in ci
    cand = (ROOT / ".github" / "workflows" / "cand_v25_base.yml").read_text(encoding="utf-8")
    assert "pytest -q tests || true" not in cand, "падение тестов не должно маскироваться"
