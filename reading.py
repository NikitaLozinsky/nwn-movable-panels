"""Optional fullscreen reading preset. Touch only width and height, never the desktop."""

import re
from pathlib import Path

SETTINGS = Path.home() / "Documents" / "Neverwinter Nights" / "settings.tml"
NATIVE = (3440, 1440)
LARGE = (2560, 1080)


def dimensions(data, target=None):
    section = re.search(rb"(?m)^[ \t]*\[graphics\.window\.fullscreen\][^\[]*", data)
    if not section:
        raise ValueError("Не найден блок разрешения NWN")
    block = section[0]
    size = []
    for i, key in enumerate((b"width", b"height")):
        pattern = rb"(?m)^([ \t]*" + key + rb"[ \t]*=[ \t]*)(\d+)"
        values = re.findall(pattern, block)
        if len(values) != 1:
            raise ValueError("Не удалось прочитать разрешение NWN")
        size.append(int(values[0][1]))
        if target:
            block = re.sub(pattern, lambda m: m[1] + str(target[i]).encode(), block)
    return tuple(size), data[: section.start()] + block + data[section.end() :]


def set_mode(settings, marker, large):
    if not large and not marker.exists():
        return
    raw = settings.read_bytes()
    current, new = dimensions(raw, LARGE if large else NATIVE)
    if large:
        if not re.search(rb'\[graphics\.window\][^\[]*?mode\s*=\s*"exclusive"', raw):
            raise ValueError("Для крупного интерфейса нужен полноэкранный режим NWN.")
        if current == LARGE:
            return
        if current != NATIVE:
            raise ValueError("Этот режим настроен для 3440×1440.")
        marker.write_text("3440x1440", encoding="ascii")
    elif current != LARGE:
        marker.unlink()
        return
    temp = settings.with_name(settings.name + ".panels.tmp")
    try:
        temp.write_bytes(new)
        if settings.read_bytes() != raw:
            raise RuntimeError("Настройки NWN изменились во время запуска.")
        temp.replace(settings)
    finally:
        temp.unlink(missing_ok=True)
    if not large:
        marker.unlink()
