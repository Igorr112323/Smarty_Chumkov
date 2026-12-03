"""Generate the data-freeze README only from pinned, hashed Actions evidence."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import sha256


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", default="data")
    args = parser.parse_args(argv)
    directory = Path(args.directory)
    evidence = json.loads((directory / "freeze_evidence.json").read_text(encoding="utf-8"))
    for name, digest in evidence["files_sha256"].items():
        if sha256(directory / name) != digest:
            raise ValueError(f"pinned CI evidence SHA mismatch: {name}")
    if evidence.get("conclusion") != "success" or not evidence.get("run_url", "").startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"):
        raise ValueError("successful project CI evidence required")
    manifest = json.loads((directory / "frozen_manifest.json").read_text(encoding="utf-8"))
    qc = json.loads((directory / "qc.json").read_text(encoding="utf-8"))
    lines = ["# Data registry — CI freeze", "", "Автоматически создано `tools/summarize_data_release.py`; числа не редактировать вручную.", "", f"Версия: `{manifest['version']}`. [Acceptance run]({evidence['run_url']}), source `{evidence['head_sha']}`.", "", "Это структурный QC, не семантическая приёмка модели и не заявление о ручной проверке синтетики. Все исходные наблюдения held сохранены; positive annotation aggregation P1 раскрывается ниже.", "", "| Split | Пар | Спанов | Нормализованных повторов | QC |", "|---|---:|---:|---:|---|"]
    for role, result in qc["datasets"].items():
        lines.append(f"| {role} | {result['pairs']} | {result['spans']} | {result['normalized_input_repeats']} | {'pass' if result['ok'] else 'FAIL'} |")
    lines += ["", f"Карантин train: **{manifest['quarantine_count']}** наблюдений. Причины и SHA — в manifest/артефактах run. Пересечения между splits:", "", "| Пара splits | Document keys | Pair IDs | Document+answer |", "|---|---:|---:|---:|"]
    for row in qc["isolation"]["comparisons"]:
        lines.append(f"| {row['left']} / {row['right']} | {row['document_key_intersection']} | {row['pair_id_intersection']} | {row['document_answer_intersection']} |")
    lines += ["", "Число наблюдений, затронутых P1: `" + json.dumps(manifest["positive_annotation_reconciliations"], ensure_ascii=False, sort_keys=True) + "`.", "", "## SHA-256 выходов", "", "| Файл | SHA-256 |", "|---|---|"]
    for name, info in manifest["outputs"].items():
        lines.append(f"| {name} | `{info['sha256']}` |")
    lines += ["", "В Git хранятся только публичные fingerprints, SHA-manifest, QC и run identity. JSONL выходы — CI artifacts; защищённый held не загружается для разработки.", "", "Development-команда без чтения held:", "", "```sh", "python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data", "```", "", "Старые модели **не** становятся чистыми после фильтрации данных. Следующий gate — независимая semantic acceptance и переобучение только на этом train/val registry."]
    (directory / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
