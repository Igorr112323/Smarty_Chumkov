import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
LIMIT_BYTES = 600000
README = """spanver {version}

Локальная проверка ответа модели против документа.

Установка: распаковать архив рядом с рабочим каталогом, Python 3.10+.

Компактный режим (по умолчанию, только стандартная библиотека):
  python -m spanver verify --answer answer.txt --document doc.txt
  python -m spanver verify --answer-file answer.txt --document-file doc.txt
  from spanver.product import verify  # verify(answer, document)
  Общедоступная сборка использует встроенный ранжировщик для неоднозначных случаев.
  Выбор исторического алгоритма доступен через --backend lexical.
  python -m spanver serve --port 8765
  страница: http://localhost:8765/
  start и end задают первый и последний символ с нуля включительно.
  ai_share оценивает долю некопированных предложений в смеси. Авторство неизвестно.
  answer_risk: максимум risk выданных spans; пустой список = 0.
  Это описательная агрегация, не вероятность и не авторство.

Обновление каталога (код, конфиг и веса должны быть внутри CURRENT):
  python -m spanver update --current CURRENT --candidate NEW --sha256-manifest SHA256.json
  python -m spanver rollback --current CURRENT
SHA256.json — доверенный JSON-манифест относительных путей. Подготовка у поставщика:
  python -m spanver update-manifest --directory NEW > SHA256.json
Хеши не подтверждают авторство, smoke исполняет код, симлинки запрещены.
Только доверенный кандидат; папки не перекрываются, остановите процессы.
Сохраняются CURRENT.previous и CURRENT.replaced; rollback сохраняет замену.
При повторном обновлении вручную сохраните и освободите служебные копии.

Модельный режим (нужны torch и локальный encoder bundle; для HF также transformers):
  python -m spanver verify --backend model --weights models\\encoder --answer a.txt --document d.txt
  python -m spanver serve --port 8765 --backend model --weights models\\encoder
  CI-trained ensemble head включена: spanver/model_head.json (lexical+frozen encoder).
  Энкодер: offline assembled models\\rubert-tiny2, head привязана к encoder/tokenizer/schema.
  Это development delivery, не held/full-product quality acceptance.
  tools/run_model_eval.py retired: он не обучает head и отказывает до IO.

Inference не использует сеть и GPU. spanver/splits.json — исторический artifact,
не approved training registry. Поддерживается только SHA-pinned clean train/val;
held разрешён отдельному manual/nightly acceptance после полного provenance gate.
"""


def version():
    text = (ROOT / "spanver" / "__init__.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "0.0.0"


# Explicit production CLI/API import closure, retained public legacy entrypoints
# and their data assets. Never auto-include research modules found in spanver/.
# Order preserves the existing deterministic delivery (Python, JSON, zlib).
PRODUCTION_MANIFEST = (
    '__init__.py',
    '__main__.py',
    'answer_json.py',
    'answer_risk.py',
    'api.py',
    'web.py',
    'product.py',
    'compact_claims.py',
    'claim_inference.py',
    'support_windows.py',
    'evidence34.py',
    'assertions.py',
    'batched_features.py',
    'boundaries.py',
    'build.py',
    'candidates.py',
    'claim_evidence.py',
    'claims.py',
    'cli.py',
    'compiled_encoder.py',
    'compliance.py',
    'decode.py',
    'detector.py',
    'encoder_adapter.py',
    'ensemble.py',
    'entity_support.py',
    'eval_report.py',
    'evaluate.py',
    'exact_forests.py',
    'fast_features.py',
    'fresh_ranker.py',
    'io_csv.py',
    'io_parquet.py',
    'levers_runtime_v6.py',
    'lexfeat.py',
    'lexical_v6.py',
    'local_model.py',
    'local_ranker.py',
    'locate.py',
    'logic_support.py',
    'lt/__init__.py',
    'lt/base.py',
    'lt/compat.py',
    'lt/evaluator.py',
    'lt/trainer.py',
    'lt/transformer.py',
    'model_features.py',
    'model_runtime.py',
    'model_score.py',
    'module.py',
    'multispan.py',
    'pair_verifier.py',
    'pairs.py',
    'precision.py',
    'protocol_candidates.py',
    'qc.py',
    'quantized_encoder.py',
    'question_features.py',
    'ragtruth.py',
    'ranker.py',
    'report.py',
    'russian_stem.py',
    'selective_refinement.py',
    'share_calibration.py',
    'snap.py',
    'span_confidence.py',
    'span_detector.py',
    'split.py',
    'splits.py',
    'stage_train.py',
    'token_ranges.py',
    'tree_model.py',
    'types.py',
    'boundary_config.json',
    'decoder_config.json',
    'model_head.json',
    'multispan_config.json',
    'precision_config.json',
    'ranker_weights.json',
    'share_calibration.json',
    'span_confidence.json',
    'splits.json',
    'type_thresholds.json',
    'update.py',
    'ranker_weights_v26.zlib',
)


def collect():
    files = [ROOT / "spanver" / name for name in PRODUCTION_MANIFEST]
    if any(not path.is_file() or path.is_symlink() for path in files):
        raise ValueError("complete regular production manifest required")
    return files


def build(out="artifacts"):
    target_dir = Path(out)
    target_dir.mkdir(parents=True, exist_ok=True)
    name = f"spanver-{version()}.zip"
    target = target_dir / name
    files = collect()
    payload = README.format(version=version()).encode("utf-8")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            arcname = f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}"
            info = zipfile.ZipInfo(arcname, date_time=FIXED_TIME)
            info.create_system = 3
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes(), compresslevel=9)
        info = zipfile.ZipInfo("README.txt", date_time=FIXED_TIME)
        info.create_system = 3
        info.external_attr = 0o644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, payload, compresslevel=9)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    size = target.stat().st_size
    summary = {
        "package": name,
        "bytes": size,
        "size_kb": round(size / 1024.0, 1),
        "limit_bytes": LIMIT_BYTES,
        "under_limit": size <= LIMIT_BYTES,
        "sha256": digest,
        "files": [f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}" for path in files] + ["README.txt"],
        "python_requires": ">=3.10",
        "version": version(),
    }
    (target_dir / "package.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"package {name}")
    print(f"bytes {size}")
    print(f"size_kb {summary['size_kb']}")
    print(f"under_limit {summary['under_limit']}")
    print(f"sha256 {digest}")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts")
    parser.add_argument("--update-pin", action="store_true", help="Обновить проверяемый package.sha256; изменение должно войти в PR")
    args = parser.parse_args(argv)
    target = build(args.out)
    if args.update_pin:
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        (ROOT / "package.sha256").write_text(f"{digest}  {target.name}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
