"""Runtime interface scale preferences for the supported NWN build."""

import json
import logging
from pathlib import Path


def command(keys):
    if not keys(0x11) or keys(0x12):
        return None
    if keys(0x30) or keys(0x60):
        return "save" if keys(0x10) else "reset"
    if keys(0xBB) or keys(0x6B):
        return "up"
    if keys(0xBD) or keys(0x6D):
        return "down"


def limit(size):
    return max(10, min(18, size[0] // 105, size[1] // 65))


class Zoom:
    def __init__(self, folder):
        self.file = Path(folder) / "scale.json"
        self.choice = None
        self.previous = None
        if self.file.is_file():
            try:
                value = json.loads(self.file.read_text(encoding="utf8"))["percent"]
                if type(value) != int or value not in range(100, 181, 10):
                    raise ValueError()
                self.choice = value // 10
            except (ValueError, TypeError, KeyError):
                logging.warning("Invalid scale.json, using game setting")

    def update(self, keys, size, live, blocked):
        key = command(keys)
        # Releasing Shift before 0 must not turn a save into a reset.
        edge = key != self.previous and not (
            key in ("save", "reset") and self.previous in ("save", "reset")
        )
        self.previous = key
        if self.choice is None and key is None:
            return live, False
        if self.choice is None:
            self.choice = round(live * 10)
        saved = False
        if edge and key:
            value = min(limit(size), self.choice)
            if key == "reset":
                self.choice = 10
            elif key == "up":
                self.choice = min(limit(size), value + 1)
            elif key == "down":
                self.choice = max(10, value - 1)
            elif key == "save":
                tmp = self.file.with_suffix(".tmp")
                tmp.write_text(json.dumps({"percent": value * 10}), encoding="utf8")
                tmp.replace(self.file)
                saved = True
            logging.info("Scale %s %d%%", key, self.choice * 10)
        target = 1.0 if blocked else min(self.choice, limit(size)) / 10
        return target, saved


def physical_origin(left, top, width, scale):
    """Convert a desired screen position to NWN's center-anchored logical position."""
    if scale == 1:
        return left, top
    return round((left + width * (scale - 1) / 2) / scale), round(top / scale)
