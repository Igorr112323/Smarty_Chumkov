"""Чтение JSON-ресурсов пакета, сжатых или сырых.

Поставочный архив ограничен 600 КиБ. Крупные JSON (`ranker_weights.json`,
`splits.json`) лежат в нём сжатыми zlib с фиксированным уровнем — иначе
лимит нарушается. Чтобы один и тот же код работал и с репозиторием, и с
архивом, чтение идёт через эту функцию: она определяет по сигнатуре, сжат
файл или нет.
"""

import json
import zlib
from pathlib import Path

# zlib-поток с уровнем 9 и словарём 32K начинается с 0x78 (CMF=0x78).
ZLIB_MAGIC = 0x78


def read_bytes(path):
    data = Path(path).read_bytes()
    if data[:1] and data[0] == ZLIB_MAGIC:
        return zlib.decompress(data)
    return data


def load_json(path):
    return json.loads(read_bytes(path).decode("utf-8"))
