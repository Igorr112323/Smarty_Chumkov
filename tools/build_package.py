import argparse
import hashlib
import json
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
LIMIT_BYTES = 614400
README = """spanver {version}

Локальная проверка ответа модели против документа.

Установка: распаковать архив рядом с рабочим каталогом, Python 3.10+.

Лексический режим (по умолчанию, только стандартная библиотека, без torch):
  python -m spanver verify --answer answer.txt --document doc.txt
  python -m spanver verify --answer answer.txt --document doc.txt --question "Когда основана Москва?"
      (с вопросом включается модель v26: 37 признаков + 15 вопросных; веса в ranker_weights_v26.zlib)
  python -m spanver serve --port 8765
  страница: http://127.0.0.1:8765/

Модельный режим (нужны torch, transformers и каталог весов rubert-tiny2):
  python -m spanver verify --backend model --weights models\\rubert-tiny2 --answer a.txt --document d.txt
  python -m spanver serve --port 8765 --backend model --weights models\\rubert-tiny2
  головка и порог берутся из artifacts/model_head.json (создаёт tools/run_model_eval.py)

Сеть и GPU не используются. Канонический сплит: spanver/splits.json.

О метриках ответа:
  ai_share          — доля предложений ответа, лексически не подтверждённых
                      документом (0..1). Это НЕ измеренная доля текста,
                      написанного ИИ; см. artifacts/calibration_v31.md.
  meta.ai_share_attention — то же по признакам внимания на документ.
  meta.ai_share_anchor    — доля токенов без опоры на документ.
  Оба дополнительных поля монотонны по доле ИИ (Спирмен ~0.86), но в шкалу
  0..1 не откалиброваны; в допуск +-0.25 попадает 77% известных смесей.

Сторонний код: spanver/lt/* — производные LettuceDetect (MIT, (c) KR Labs);
текст лицензии и уведомления включены в архив (LICENSE-LETTUCEDETECT, THIRD_PARTY.md).
"""


def version():
    text = (ROOT / "spanver" / "__init__.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "0.0.0"


# Экспериментальные веса не входят в поставку: продукт по умолчанию их не
# использует, а размер пакета ограничен 0,6 МБ (ТЗ п. 4.2). Файлы остаются в
# репозитории как воспроизводимый артефакт исследования. Рантайм v32
# (spanver/ranker_v32.py) в пакет входит: он активируется только при явном
# наличие весов, то есть после отдельного решения о смене версии.
EXCLUDE = {"ranker_weights_v32.json", "ranker_weights_v33.json"}



def collect():
    files = []
    for pattern in ("**/*.py", "**/*.json", "**/*.zlib"):
        for path in sorted((ROOT / "spanver").glob(pattern)):
            if "__pycache__" in path.parts or path.name in EXCLUDE:
                continue
            files.append(path)
    return files


def legal_files():
    """Обязательные уведомления: MIT требует включать текст лицензии и копирайт.

    В поставочном архиве есть производные файлы LettuceDetect (`spanver/lt/*`),
    поэтому текст лицензии обязан ехать вместе с ними.
    """
    notices = []
    for name in ("LICENSE-LETTUCEDETECT", "THIRD_PARTY.md"):
        path = ROOT / name
        if path.is_file():
            notices.append((name, path.read_bytes()))
    return notices


def _stored(path):
    """Файлы кладутся в ZIP_STORED без сжатия.

    Исключение — крупные JSON, которые раздувают пакет выше 600 КиБ: они
    сжимаются zlib с фиксированным уровнем 9. Уровень фиксирован, поэтому
    результат воспроизводим в пределах одной версии zlib; чтобы хеш не зависел
    от неё, для этих файлов дополнительно печатается их несжатая sha256.
    """
    if path.suffix == ".json" and path.stat().st_size > 40_000:
        return zlib.compress(path.read_bytes(), 9), True
    return path.read_bytes(), False


def build(out="artifacts"):
    target_dir = Path(out)
    target_dir.mkdir(parents=True, exist_ok=True)
    name = f"spanver-{version()}.zip"
    target = target_dir / name
    files = collect()
    payload = README.format(version=version()).encode("utf-8")
    raw_digests = {}
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as archive:
        for path in files:
            arcname = f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}"
            info = zipfile.ZipInfo(arcname, date_time=FIXED_TIME)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_STORED
            content, compressed = _stored(path)
            if compressed:
                raw_digests[arcname] = hashlib.sha256(path.read_bytes()).hexdigest()
            archive.writestr(info, content)
        info = zipfile.ZipInfo("README.txt", date_time=FIXED_TIME)
        info.external_attr = 0o644 << 16
        info.compress_type = zipfile.ZIP_STORED
        archive.writestr(info, payload)
        for name, content in legal_files():
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, content)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    size = target.stat().st_size
    summary = {
        "package": name,
        "bytes": size,
        "size_kb": round(size / 1024.0, 1),
        "limit_bytes": LIMIT_BYTES,
        "under_limit": size <= LIMIT_BYTES,
        "sha256": digest,
        "files": [f"spanver/{path.relative_to(ROOT / 'spanver').as_posix()}" for path in files]
        + ["README.txt"]
        + [name for name, _content in legal_files()],
        "licenses_included": [name for name, _content in legal_files()],
        "deflated_members_sha256": raw_digests,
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
    args = parser.parse_args(argv)
    build(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
