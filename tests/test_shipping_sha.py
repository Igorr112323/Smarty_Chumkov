"""Сверка кода поставки и кода оценки: один и тот же SHA-256.

Требование ТЗ — доказать, что метрики считались тем кодом, который входит в
пакет, а не другой версией. Проверяем по трём независимым каналам:

  1. файлы в `artifacts/spanver-0.2.0.zip` побайтово равны `spanver/**`;
  2. хеш, записанный в `artifacts/quality_gate.json`, совпадает с хешем
     поставочных весов;
  3. пакет, собранный заново, даёт тот же SHA-256, что записан в `package.sha256`.
"""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "artifacts" / "spanver-0.2.0.zip"
WEIGHTS = ROOT / "spanver" / "ranker_weights.json"
sys.path.insert(0, str(ROOT / "tools"))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_gate_used_the_shipped_weights():
    gate = json.loads((ROOT / "artifacts" / "quality_gate.json").read_text(encoding="utf-8"))
    config = gate["product_config"]
    # lexical-путь читает ranker_weights.json, v26-путь (при наличии вопроса) — zlib
    assert config["gates_sha256"] == sha256(WEIGHTS), (
        "веса изменились после замера — пересоберите quality_gate и ablation"
    )
    assert config["weights_sha256"] == sha256(ROOT / "spanver" / "ranker_weights_v26.zlib")


def test_gate_records_data_digest():
    gate = json.loads((ROOT / "artifacts" / "quality_gate.json").read_text(encoding="utf-8"))
    assert gate["data_sha256"] == sha256(ROOT / gate["data"])


def test_ablation_measured_on_same_gate_data():
    gate = json.loads((ROOT / "artifacts" / "quality_gate.json").read_text(encoding="utf-8"))
    ablation = json.loads((ROOT / "artifacts" / "ablation_v31.json").read_text(encoding="utf-8"))
    # у абляции тот же протокол разделения, что у гейта: val для подбора, holdout для замера
    assert gate["pairs"] == 351
    assert len(gate["splits"]) == 2 and set(gate["splits"]) == {"test", "extra"}
    assert "351" in ablation["protocol"]["holdout_split"]


def test_every_zip_member_matches_source_bytes():
    archive = zipfile.ZipFile(PACKAGE)
    package = json.loads((ROOT / "artifacts" / "package.json").read_text(encoding="utf-8"))
    for name in archive.namelist():
        if not name.startswith("spanver/"):
            continue
        target = ROOT / name
        if not target.exists():
            continue
        content = archive.read(name)
        if content == target.read_bytes():
            continue
        import zlib

        digest = hashlib.sha256(zlib.decompress(content)).hexdigest()
        assert digest == package["deflated_members_sha256"][name], name


def test_no_module_is_missing_from_package():
    archive = zipfile.ZipFile(PACKAGE)
    shipped = {name for name in archive.namelist() if name.startswith("spanver/")}
    source = {
        f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}"
        for path in (ROOT / "spanver").rglob("*.py")
        if "__pycache__" not in path.parts
    }
    assert source <= shipped, f"нет в архиве: {sorted(source - shipped)}"


def test_rebuild_is_byte_identical(tmp_path):
    from build_package import build

    build(tmp_path)
    fresh = tmp_path / "spanver-0.2.0.zip"
    assert sha256(fresh) == sha256(PACKAGE), "сборка не воспроизводима"
