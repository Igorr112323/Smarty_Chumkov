"""Оценка доли участия языковой модели в тексте (0..1).

Задача из ТЗ: «оценка доли участия языковой модели будет вычисляться от 0 до 1
с калибровкой на наборе с известной долей смеси текстов (шаг 0,25)».

Здесь собраны три независимых оценки, чтобы решение принималось по измерению,
а не по названию переменной:

* ``raw_support`` — доля токенов текста, лексически поддержанных документом
  (историческое значение ``ai_share_raw``, оставлено для совместимости);
* ``copy_share`` — доля символов, дословно скопированных из документа
  (``ai_share_anchor``);
* ``style_share`` — доля предложений, не подтверждённых документом
  (``ai_share_attention``).

Калибровочная таблица строится не здесь, а скриптом
``tools/calibrate_share_v32.py`` только на train-части; в рантайм попадает
результат в ``spanver/share_calibration.json``. Если файла нет, калибровка
тождественная, и это видно по полю ``calibration`` в ``meta``.
"""

from __future__ import annotations

import json
from pathlib import Path

CALIBRATION_FILE = Path(__file__).with_name("share_calibration.json")

#: имя сигнала по умолчанию — тот, который прошёл проверку на смесях
DEFAULT_SIGNAL = "style_share"


def piecewise(points, value):
    """Кусочно-линейная интерполяция по точкам [(x, y), ...]."""
    if not points:
        return max(0.0, min(1.0, value))
    ordered = sorted(points)
    if value <= ordered[0][0]:
        return ordered[0][1]
    for index in range(1, len(ordered)):
        left_x, left_y = ordered[index - 1]
        right_x, right_y = ordered[index]
        if value <= right_x:
            width = right_x - left_x
            if width <= 0:
                return right_y
            weight = (value - left_x) / width
            return left_y + weight * (right_y - left_y)
    return ordered[-1][1]


def load_calibration(path=None):
    target = Path(path) if path else CALIBRATION_FILE
    if not target.is_file():
        return {"signal": DEFAULT_SIGNAL, "points": [], "metrics": {}, "source": "identity"}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"signal": DEFAULT_SIGNAL, "points": [], "metrics": {}, "source": "identity"}
    data.setdefault("signal", DEFAULT_SIGNAL)
    data.setdefault("points", [])
    data.setdefault("metrics", {})
    return data


def calibrate(value, calibration=None):
    """Переводит сырой сигнал в долю 0..1 по калибровке из файла."""
    data = calibration or load_calibration()
    points = [(float(x), float(y)) for x, y in data.get("points") or []]
    if not points:
        return max(0.0, min(1.0, float(value))), data
    return max(0.0, min(1.0, piecewise(points, float(value)))), data
