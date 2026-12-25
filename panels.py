"""NWN:EE 89.8193.37-17 x64. Movable panels and live interface size."""

import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import logging
import os
import sys
from reading import SETTINGS, set_mode
import re
import math
from zoom_ui import Zoom, physical_origin
from pathlib import Path
import struct
import time

ROOT = Path(__file__).resolve().parent
GAME = ROOT.parents[1] / "bin" / "win32" / "nwmain.exe"
BUILD = "3b7cb1252e0edb2ce22d7971f333aade027039ae30a45b4bc64732c3e6bec73a"
PANELS = set(
    "DIALOG INV JNL_PANEL CHRSHT CHRSHT2 SPELLBOOK SPELLMEMORIZ STORE BARTER MAPGEN IG_PVP EXAM_ITEM EXAM_ITEM1 LVLUP_SUM".split()
)
RESIZE = "CharSheet_ResizebarViewport"


def suffix(name):
    return (name if name == RESIZE else "PNL_" + name).encode() + b"\0"


K, U = c.windll.kernel32, c.windll.user32
K.OpenProcess.restype = U.GetForegroundWindow.restype = c.c_void_p
U.SetProcessDPIAware()
ptr = c.c_void_p
viewport = struct.Struct("<4f")
zero = bytes(16)


def path_for(handle):
    buf = c.create_unicode_buffer(32768)
    n = w.DWORD(len(buf))
    if K.QueryFullProcessImageNameW(handle, 0, buf, c.byref(n)):
        return Path(buf.value)


def find_game():
    ids = (w.DWORD * 8192)()
    length = w.DWORD()
    if not K.K32EnumProcesses(ids, c.sizeof(ids), c.byref(length)):
        raise c.WinError()
    for pid in ids[: length.value // 4]:
        handle = ptr(K.OpenProcess(0x1000, False, pid))
        if handle:
            try:
                if path_for(handle) == GAME:
                    return pid
            finally:
                K.CloseHandle(handle)


def down(key):
    return bool(U.GetAsyncKeyState(key) & 0x8000)


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(path)


class Panels:
    def __init__(self, pid, game, config):
        if (
            c.sizeof(ptr) != 8
            or game.name.lower() != "nwmain.exe"
            or hashlib.sha256(game.read_bytes()).hexdigest() != BUILD
        ):
            raise RuntimeError("Требуется NWN:EE Steam 89.8193.37-17 x64")
        self.pid = pid
        self.handle = ptr(K.OpenProcess(0x101438, False, pid))
        if not self.handle:
            raise c.WinError()
        base = ptr()
        count = w.DWORD()
        if (
            path_for(self.handle) != game
            or not K.K32EnumProcessModules(
                self.handle, c.byref(base), 8, c.byref(count)
            )
            or not base.value
        ):
            raise RuntimeError("Не удалось определить версию запущенной игры")
        self.camera = struct.pack("<Q", base.value + 0xD82E08)
        self.scene = struct.pack("<Q", base.value + 0xD8DD30)
        self.zoom = Zoom(config.parent)
        self.scale_addr = base.value + 0x13016A4
        self.fonts_addr = base.value + 0x140B2F8
        self.fonts_count_addr = base.value + 0x140B300
        self.nui_dirty_addr = base.value + 0x12996E0
        self.nui_scale_addr = base.value + 0x12996E4
        self.moved = {}
        self.sheet_offsets = {}
        self.config = config
        self.saved = json.loads(config.read_text()) if config.exists() else {}
        self.gui_manager = base.value + 0x12DF8B0
        self.known = {}
        self.previous = {}
        self.drag = None
        self.recheck = 0
        self.node = struct.pack("<Q", base.value + 0xD88A00)
        self.held = False
        self.resetting = False
        self.active = {}
        self.edits = {}
        self.baselines = {}

    def read(self, address, length):
        data = c.create_string_buffer(length)
        if K.ReadProcessMemory(self.handle, ptr(address), data, length, None):
            return data.raw
        return b""

    def pointer(self, addr):
        if not addr:
            return 0
        raw = self.read(addr, 8)
        return struct.unpack("<Q", raw)[0] if raw else 0

    def scan(self):
        # Traverse the game's active GUI list, in back-to-front order.
        manager = self.pointer(self.gui_manager)
        head = self.pointer(self.pointer(manager))
        item = self.pointer(head)
        seen = set()
        panels = {}
        while item and item not in seen and len(seen) < 256:
            seen.add(item)
            obj = self.pointer(item + 16)
            item = self.pointer(item + 8)
            if not obj:
                continue
            model = self.read(obj + 28, 64).split(b"\0")[0].decode("ascii", "replace")
            if not model.startswith("PNL_"):
                continue
            name = model[4:]
            if name not in PANELS and not re.fullmatch(r"MAPGEN_\d+x\d+", name):
                continue
            camera = self.pointer(self.pointer(obj + 0xB8) + 8)
            if not camera:
                continue
            if name.startswith("MAPGEN"):
                name = (
                    self.read(camera + 44, 64)
                    .split(b"\0")[0]
                    .decode("ascii", "replace")[14:]
                )
                if not re.fullmatch(r"MAPGEN_\d+x\d+", name):
                    continue
            panels[camera] = name
            if name == "CHRSHT":
                resize = self.pointer(self.pointer(obj + 0x7E0) + 8)
                if resize:
                    panels[resize] = RESIZE
        self.known = panels

    def state(self, addr, name):
        obj = self.read(addr, 1256)
        if obj[:8] != self.camera or not obj[44:].startswith(
            b"cameraGUI_" + suffix(name)
        ):
            return
        scene = struct.unpack_from("<Q", obj, 144)[0]
        if not scene:
            return
        data = self.read(scene, 444)
        if data[:8] != self.scene or not data[240:].startswith(
            b"sceneGUI_" + suffix(name)
        ):
            return
        return scene, data[440:444], obj[1240:1256]

    def apply(self, addr, name, state, target):
        old = state[2]
        if old == target:
            return
        if old not in (
            self.baselines.get((addr, name), zero),
            self.edits.get((addr, name)),
        ):
            return
        check = self.state(addr, name)
        if not check or check[0] != state[0] or check[2] != old:
            return
        if not K.WriteProcessMemory(self.handle, ptr(addr + 1240), target, 16, None):
            raise c.WinError()
        self.edits[addr, name] = target

    def models(self, scene):
        # NWN stores child controls separately in the scene. The first entry is the camera.
        info = self.read(scene + 304, 12)
        if not info:
            return []
        array, count = struct.unpack("<QI", info)
        if not 1 < count <= 4096:
            return []
        return [a for (a,) in struct.iter_unpack("<Q", self.read(array, count * 8))]

    def model(self, addr, scene):
        data = self.read(addr, 180)
        if data[:8] != self.node or struct.unpack_from("<Q", data, 136)[0] != scene:
            return
        x, y, z = struct.unpack_from("<fff", data, 168)
        if all(math.isfinite(v) and abs(v) < 10000 for v in (x, y, z)):
            return data[36:100].split(b"\0")[0], x, y, z

    def root(self, state, name):
        nodes = self.models(state[0])
        if not nodes:
            return
        for addr in nodes[1:25]:
            data = self.model(addr, state[0])
            if data and (
                data[0] == suffix(name)[:-1]
                or (
                    name.startswith("MAPGEN")
                    and re.fullmatch(rb"PNL_MAPGEN_\d+x\d+", data[0])
                )
            ):
                return addr, data

    def move_map(self, addr, name, state, root, dx, dy):
        # Moving only the frame would strand terrain, notes and pins at their old position.
        if not (dx or dy):
            return
        scene = state[0]
        check = self.state(addr, name)
        if not check or check[0] != scene:
            return
        for node in self.models(scene)[1:]:
            data = self.model(node, scene)
            if not data or not (node == root or data[0].startswith(b"CTL_")):
                continue
            raw = struct.pack("<ff", data[1] + dx / 100, data[2] - dy / 100)
            if not K.WriteProcessMemory(self.handle, ptr(node + 168), raw, 8, None):
                raise c.WinError()

    def write(self, address, data):
        if not K.WriteProcessMemory(self.handle, ptr(address), data, len(data), None):
            raise c.WinError()

    def refresh_fonts(self, target):
        raw = self.read(self.fonts_count_addr, 4)
        if not raw:
            return 0
        count = struct.unpack("<i", raw)[0]
        if not 0 < count <= 65536:
            return 0
        array = self.pointer(self.fonts_addr)
        if not array:
            return 0
        entries = self.read(array, count * 8)
        if len(entries) != count * 8:
            return 0
        refreshed = 0
        for (font,) in struct.iter_unpack("<Q", entries):
            if not font:
                continue
            info = self.pointer(font + 0x40)
            if not info:
                continue
            flags = self.read(info + 0x68, 2)
            if len(flags) == 2 and flags[0] == 1 and flags[1] == 0:
                self.write(info + 0x69, b"\x01")
                refreshed += 1
        self.write(self.nui_scale_addr, struct.pack("<f", target))
        self.write(self.nui_dirty_addr, b"\x01")
        logging.info("Refreshed %d TTF fonts for scale %.1fx", refreshed, target)
        return refreshed

    def scale(self, size, blocked):
        raw = self.read(self.scale_addr, 4)
        if not raw:
            return 1.0
        live = struct.unpack("<f", raw)[0]
        if not 1 <= live <= 8:
            return 1.0
        target, saved = self.zoom.update(down, size, live, blocked)
        if saved:
            U.MessageBeep(0x40)
        if abs(live - target) > 0.0005 and 1 <= target <= 1.8:
            self.write(self.scale_addr, struct.pack("<f", target))
            self.refresh_fonts(target)
        return round(target, 2)

    def sheet_clip(self, addr, state, pixels):
        # The resizable sheet has an independent clipping plane and camera origin.
        raw = self.read(addr + 180, 4)
        if not raw:
            return
        current = struct.unpack("<f", raw)[0]
        if not math.isfinite(current) or abs(current) > 100:
            return
        old = self.sheet_offsets.get(addr)
        baseline = old[1] if old and abs(current - old[0]) < 0.001 else current
        target = baseline - pixels / 100
        if abs(current - target) < 0.001:
            return
        check = self.state(addr, "CHRSHT")
        if not check or check[0] != state[0]:
            return
        if not K.WriteProcessMemory(
            self.handle, ptr(addr + 180), struct.pack("<f", target), 4, None
        ):
            raise c.WinError()
        self.sheet_offsets[addr] = (target, baseline)

    def translate(self, addr, name, state, node, x, y, origin, size):
        scene = state[0]
        data = self.model(node, scene)
        if not data:
            return
        before = round(data[1] * 100), size[1] - round(data[2] * 100)
        if before == (x, y):
            return
        check = self.state(addr, name)
        if not check or check[0] != scene:
            return
        dx, dy = x - before[0], y - before[1]
        for item in self.models(scene)[1:]:
            ctrl = self.model(item, scene)
            if not ctrl:
                continue
            raw = struct.pack("<ff", ctrl[1] + dx / 100, ctrl[2] - dy / 100)
            if not K.WriteProcessMemory(self.handle, ptr(item + 168), raw, 8, None):
                raise c.WinError()
        if (x, y) == origin:
            self.moved.pop(addr, None)
        else:
            self.moved[addr] = (node, (x, y), origin)

    def tick(self, hw, size, mouse, move, reset):
        now = time.monotonic()
        pressed = move and not self.held
        self.held = move
        if now >= self.recheck or pressed:
            self.scan()
            self.recheck = now + 0.045
        width, height = size
        layout = self.saved.setdefault("%dx%d" % size, {})
        if reset and not self.resetting:
            layout.clear()
            self.drag = None
            save(self.config, self.saved)
        self.resetting = reset
        if not move and self.drag:
            save(self.config, self.saved)
            self.drag = None
        visible = {}
        for addr, name in list(self.known.items()):
            state = self.state(addr, name)
            if not state or (
                self.previous.get(addr) == state[:2]
                and now - self.active.get(addr, 0) > 0.16
            ):
                continue
            if self.previous.get(addr) != state[:2]:
                self.active[addr] = now
                self.previous[addr] = state[:2]
            if name == RESIZE:
                continue
            root = self.root(state, name)
            if not root:
                continue
            node, (modelname, fx, fy, z) = root
            ismap = name.startswith("MAPGEN")
            key = "MAP" if ismap else name
            x, y = round(fx * 100), height - round(fy * 100)
            prior = self.moved.get(addr)
            if prior and prior[:2] == (node, (x, y)):
                x, y = prior[2]
            else:
                self.moved.pop(addr, None)
            if key == "INV" and x > width // 2:
                key = "INV_RIGHT"
            if ismap:
                # The map's stock origin is top left, with a gap before its title.
                x, y = 0, 0
            bounds = (360, 468)
            if ismap:
                cols, rows = map(int, modelname.split(b"_")[-1].split(b"x"))
                bounds = (cols * 16 + 15, rows * 16 + 95)
            elif key == "DIALOG":
                bounds = (355, 258)
            visible[addr] = (name, key, state, node, x, y, z, bounds)
        # The stock map uses independent terrain and pin projections.
        blocked = any(v[1] == "MAP" for v in visible.values())
        scale = self.scale(size, blocked)
        if scale != 1:
            for addr, (name, key, state, node, x, y, z, (bw, bh)) in list(
                visible.items()
            ):
                if key == "INV_RIGHT":
                    x = width - round((width - x) * scale)
                visible[addr] = (
                    name,
                    key,
                    state,
                    node,
                    x,
                    y,
                    z,
                    (round(bw * scale), round(bh * scale)),
                )
        if pressed and not reset:
            hits = []
            for addr, (name, key, state, node, x, y, z, bounds) in visible.items():
                old = layout.get(key, [0, 0])
                left, top = x + old[0], y + old[1]
                if scale != 1:
                    left = max(0, min(width - bounds[0], left))
                    top = max(0, min(height - bounds[1], top))
                    old = [left - x, top - y]
                if key == "MAP":
                    top += 65
                    left += 58
                    right = x + old[0] + bounds[0] - 19
                    if right - left < 8:
                        left = x + old[0] + 9
                        right = left + bounds[0] - 22
                        top += 16
                elif key == "DIALOG":
                    left += 76 * scale
                    top += 5 * scale
                    right = left + 267 * scale
                else:
                    right = left + 330 * scale
                if left <= mouse[0] < right and top <= mouse[1] < top + 17 * scale:
                    hits.append((z, addr, key, old))
            if hits:
                _, addr, key, old = max(hits)
                self.drag = addr, key, mouse, old
                logging.info("Title drag %s", key)
        if self.drag:
            addr, key, start, base = self.drag
            if addr not in visible or visible[addr][1] != key:
                self.drag = None
            else:
                _, _, _, _, x, y, _, (bw, bh) = visible[addr]
                dx, dy = mouse[0] - start[0], mouse[1] - start[1]
                if max(abs(dx), abs(dy)) >= 4 or layout.get(key) != base:
                    layout[key] = [
                        max(0, min(width - bw, x + base[0] + dx)) - x,
                        max(0, min(height - bh, y + base[1] + dy)) - y,
                    ]
        for addr, (name, key, state, node, x, y, z, bounds) in visible.items():
            dx, dy = layout.get(key, [0, 0])
            if key == "MAP":
                dx = max(0, min(dx, width - bounds[0]))
                dy = max(0, min(dy, height - bounds[1]))
                _, rx, ry, _ = self.model(node, state[0]) or (None, 0, 0, 0)
                if ry:
                    self.move_map(
                        addr,
                        name,
                        state,
                        node,
                        dx - round(100 * rx),
                        dy - height + round(100 * ry),
                    )
                continue
            if scale != 1 or addr in self.moved:
                origin = (
                    width - round((width - x) / scale) if key == "INV_RIGHT" else x,
                    y,
                )
                if scale != 1:
                    left = max(0, min(width - bounds[0], x + dx))
                    top = max(0, min(height - bounds[1], y + dy))
                    target = (
                        physical_origin(left, top, width, scale)
                        if (dx or dy)
                        else origin
                    )
                    clip = target[1] - origin[1] if name == "CHRSHT" else 0
                    self.shift(addr, name, state, 0, clip, width, height)
                    if name == "CHRSHT":
                        self.sheet_clip(addr, state, clip)
                    self.translate(addr, name, state, node, *target, origin, size)
                    continue
                if name == "CHRSHT":
                    self.sheet_clip(addr, state, 0)
                self.translate(addr, name, state, node, *origin, origin, size)
            # When the engine moves inventory to the right for a shop, prefer
            # its original right-hand dock over an offscreen saved left offset.
            if x + dx >= width - 100 or x + dx < 0:
                dx = 0
            if y + dy >= height - 40 or y + dy < 0:
                dy = 0
            self.shift(addr, name, state, dx, dy, width, height)
        for addr, name in self.known.items():
            if name == RESIZE:
                state = self.state(addr, name)
                if state:
                    self.shift(
                        addr,
                        name,
                        state,
                        *([0, 0] if scale != 1 else layout.get("CHRSHT", [0, 0])),
                        width,
                        height,
                    )

    def shift(self, addr, name, state, x, y, width, height):
        key = addr, name
        old = state[2]
        if old != self.edits.get(key):
            # Resizable panels use an oversized viewport with a nonzero origin.
            left, bottom, vw, vh = viewport.unpack(old)
            if old != zero and not (
                vw == 8192
                and 0 < vh <= 8192
                and abs(left) <= 8192
                and abs(bottom) <= 8192
            ):
                return
            self.baselines[key] = old
        base = self.baselines.get(key, zero)
        left, bottom, vw, vh = viewport.unpack(base)
        target = (
            viewport.pack(left + x, bottom - y, vw or width, vh or height)
            if x or y
            else base
        )
        self.apply(addr, name, state, target)

    def run(self):
        logging.info("Attached to NWN %d", self.pid)
        while K.WaitForSingleObject(self.handle, 16) == 258:
            hw = ptr(U.GetForegroundWindow())
            pid = w.DWORD()
            U.GetWindowThreadProcessId(hw, c.byref(pid))
            rect = w.RECT()
            if (
                pid.value != self.pid
                or not U.GetClientRect(hw, c.byref(rect))
                or rect.right < 640
                or rect.bottom < 480
            ):
                if self.drag:
                    save(self.config, self.saved)
                self.drag = None
                self.held = down(1)
                time.sleep(0.15)
                continue
            p = w.POINT()
            U.GetCursorPos(c.byref(p))
            if not U.ScreenToClient(hw, c.byref(p)):
                continue
            move = down(1)
            self.tick(
                hw,
                (rect.right, rect.bottom),
                (p.x, p.y),
                move,
                down(0x11) and down(0x12) and down(8),
            )
        if self.drag:
            save(self.config, self.saved)
        K.CloseHandle(self.handle)
        logging.info("NWN closed")


def main():
    K.CreateMutexW.restype = ptr
    mutex = K.CreateMutexW(None, False, "Local\\NWNMovablePanels")
    if K.GetLastError() == 183:
        U.MessageBoxW(
            None,
            "Уже запущено. Перетаскивай за заголовок левой кнопкой мыши.",
            "NWN Movable Panels",
            64,
        )
        return
    if not mutex:
        raise c.WinError()
    pid = find_game()
    large = "--large" in sys.argv
    marker = ROOT / "restore-resolution.flag"
    if pid and large:
        raise RuntimeError("Закрой игру и запусти ярлык крупного интерфейса повторно.")
    if not pid:
        set_mode(SETTINGS, marker, False)
        if large:
            set_mode(SETTINGS, marker, True)
    try:
        launch(pid)
    finally:
        if marker.exists() and not find_game():
            set_mode(SETTINGS, marker, False)


def launch(pid):
    if not pid:
        os.startfile("steam://rungameid/704450")
        for _ in range(300):
            time.sleep(0.5)
            pid = find_game()
            if pid:
                break
    if not pid:
        raise RuntimeError("Не удалось дождаться запуска NWN:EE")
    time.sleep(1)
    Panels(pid, GAME, ROOT / "positions.json").run()
