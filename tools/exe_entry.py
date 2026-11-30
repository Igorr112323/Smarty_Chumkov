"""Точка входа для сборки одного исполняемого файла.

Запускает тот же CLI, что и `python -m spanver`; разница только в том, что
веса ищутся в каталоге, куда PyInstaller распаковал данные (`sys._MEIPASS`).
"""

import os
import sys


def _prepare():
    if getattr(sys, "frozen", False):
        bundle = getattr(sys, "_MEIPASS", None)
        if bundle:
            sys.path.insert(0, bundle)
            os.environ.setdefault("SPANVER_BUNDLE", bundle)


def main():
    _prepare()
    from spanver.cli import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
