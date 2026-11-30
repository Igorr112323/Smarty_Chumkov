"""Сборка автономного исполняемого файла (Windows .exe или Linux ELF).

Требование календарного плана (Приложение № 4 к договору, этап 2):
«Создание лабораторного образца программного продукта в виде автономного
исполняемого файла для Windows (.exe)». Требование ТЗ п. 4.2: файл не более
9 МБ либо переносимый пакет не более 0,6 МБ для Python 3.10+.

Важно понимать, что именно собирается:

* содержимое — тот же код `spanver`, что идёт в пакет (лексический бэкенд,
  стандартная библиотека), никакой отдельной «урезанной» версии;
* PyInstaller **не умеет кросс-компиляцию**: запуск на Linux даёт Linux ELF,
  Windows .exe получается только запуском на Windows. Поэтому скрипт
  проверяет платформу и честно падает с кодом 2, если цель не совпала,
  вместо того чтобы подсунуть ELF под именем .exe;
* артефакт собирается в CI на windows-latest (workflow ``exe.yml``) и
  проверяется: запуск `--help`, размер и SHA-256.

Проверка размера лимита 9 МБ не «подкручивается»: если файл больше,
скрипт возвращает код 1 и пишет фактический размер.
"""

import argparse
import hashlib
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT_BYTES = 9 * 1024 * 1024
ENTRY = ROOT / "tools" / "exe_entry.py"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/exe")
    parser.add_argument("--work", default="build/pyinstaller")
    parser.add_argument(
        "--target",
        choices=("native", "windows"),
        default="native",
        help="native — сборка под текущую ОС; windows — требуется Windows-раннер",
    )
    parser.add_argument("--dry-run", action="store_true", help="только проверить окружение и план")
    args = parser.parse_args(argv)

    system = platform.system()
    if args.target == "windows" and system != "Windows":
        print(
            f"ОШИБКА: .exe собирается только на Windows, текущая ОС — {system}. "
            "PyInstaller не поддерживает кросс-компиляцию. Сборка выполняется на "
            "windows-latest в .github/workflows/exe.yml.",
            file=sys.stderr,
        )
        return 2

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ОШИБКА: PyInstaller не установлен (pip install pyinstaller)", file=sys.stderr)
        return 2

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--noconfirm",
        "--clean",
        "--name",
        "spanver",
        "--distpath",
        str(ROOT / args.out),
        "--workpath",
        str(ROOT / args.work),
        "--specpath",
        str(ROOT / args.work),
        "--paths",
        str(ROOT),
        # пакет читает JSON рядом с модулем — для onefile он распаковывается
        # во временный каталог, поэтому данные добавляются как данные
        "--add-data",
        f"{ROOT / 'spanver' / 'ranker_weights.json'}{';' if system == 'Windows' else ':'}spanver",
        "--add-data",
        f"{ROOT / 'spanver' / 'splits.json'}{';' if system == 'Windows' else ':'}spanver",
        "--add-data",
        f"{ROOT / 'spanver' / 'ranker_weights_v26.zlib'}{';' if system == 'Windows' else ':'}spanver",
        str(ENTRY),
    ]
    if args.dry_run:
        print("план:", " ".join(command))
        print("лимит, байт:", LIMIT_BYTES)
        return 0

    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if completed.returncode != 0:
        print(completed.stdout[-4000:])
        print(completed.stderr[-4000:], file=sys.stderr)
        return completed.returncode

    suffix = ".exe" if system == "Windows" else ""
    binary = ROOT / args.out / f"spanver{suffix}"
    if not binary.is_file():
        print(f"ОШИБКА: не найден {binary}", file=sys.stderr)
        return 1

    size = binary.stat().st_size
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    print(f"файл: {binary}")
    print(f"размер: {size} байт (лимит {LIMIT_BYTES})")
    print(f"sha256: {digest}")

    check = subprocess.run([str(binary), "--help"], capture_output=True, text=True, timeout=120)
    ok_run = check.returncode == 0 and "verify" in check.stdout
    print(f"самопроверка --help: {'ok' if ok_run else 'FAIL'}")

    (ROOT / args.out / "exe.json").parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.out / "exe.json").write_text(
        __import__("json").dumps(
            {
                "platform": system,
                "python": platform.python_version(),
                "size_bytes": size,
                "limit_bytes": LIMIT_BYTES,
                "under_limit": size <= LIMIT_BYTES,
                "sha256": digest,
                "self_check_help": ok_run,
            },
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )

    if not ok_run:
        return 1
    if size > LIMIT_BYTES:
        print("ОШИБКА: файл больше 9 МБ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
