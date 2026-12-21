"""Per-user NWN Movable Panels launcher. Never launches the game in watch mode."""

import ctypes as c
from ctypes import wintypes as w
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import subprocess
import sys
import time
import panels as mod

EXE = Path(sys.executable).resolve()
INSTALL = EXE.parent
DATA = Path(os.environ["LOCALAPPDATA"]) / "NWN-Work" / "MovablePanels"
LINK = (
    Path(os.environ["APPDATA"])
    / "Microsoft/Windows/Start Menu/Programs/Startup/NWN Movable Panels.lnk"
)
K, U = mod.K, mod.U
K.CreateMutexW.restype = c.c_void_p
K.OpenMutexW.restype = c.c_void_p
WORKER = r"Local\NWNMovablePanels"
WATCHER = WORKER + "Watcher"


def busy(name):
    handle = K.OpenMutexW(0x100000, False, name)
    if not handle:
        return False
    K.CloseHandle(c.c_void_p(handle))
    return True


def game_window():
    hwnd = c.c_void_p(U.GetForegroundWindow())
    if not hwnd:
        return None
    pid = w.DWORD()
    U.GetWindowThreadProcessId(hwnd, c.byref(pid))
    return pid.value


def watch():
    lock = K.CreateMutexW(None, False, WATCHER)
    if not lock:
        raise c.WinError()
    if K.GetLastError() == 183:
        return
    logging.info("Watching for %s", mod.GAME)
    previous = None
    failed = None
    while LINK.is_file():
        pid = game_window()
        if pid and pid != previous:
            previous = pid
            process = c.c_void_p(K.OpenProcess(0x1000, False, pid))
            if process:
                try:
                    if mod.path_for(process) == mod.GAME and pid != failed:
                        if busy(WORKER):
                            previous = None
                        else:
                            logging.info("NWN detected, PID %s", pid)
                            result = subprocess.run(
                                [str(EXE), "--attach", str(pid)], cwd=INSTALL
                            )
                            if result.returncode:
                                failed = pid
                                logging.error("Attachment failed for %s", pid)
                            else:
                                previous = None
                finally:
                    K.CloseHandle(process)
        time.sleep(1)
    logging.info("Automatic launch disabled")


def attach(pid):
    lock = K.CreateMutexW(None, False, WORKER)
    if not lock:
        raise c.WinError()
    if K.GetLastError() == 183:
        return
    # Ignore a game closed between detection and worker startup.
    if mod.find_game() != pid:
        return
    mod.Panels(pid, mod.GAME, DATA / "positions.json").run()


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    mod.ROOT = DATA
    mod.GAME = INSTALL.parents[1] / "bin" / "win32" / "nwmain.exe"
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--check":
        import hashlib

        if (
            not mod.GAME.is_file()
            or hashlib.sha256(mod.GAME.read_bytes()).hexdigest() != mod.BUILD
        ):
            sys.exit(2)
        return
    if not mod.GAME.is_file():
        raise RuntimeError(
            "Install NWNMovablePanels inside the game folder under mods."
        )
    log = "autostart.log" if mode == "--watch" else "panels.log"
    logging.basicConfig(
        handlers=[
            RotatingFileHandler(
                DATA / log, maxBytes=256000, backupCount=1, encoding="utf8"
            )
        ],
        format="%(asctime)s %(message)s",
        level=logging.INFO,
    )
    if mode == "--watch":
        watch()
    elif mode == "--attach":
        attach(int(sys.argv[2]))
    else:
        mod.main()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        logging.exception("NWN Movable Panels")
        U.MessageBoxW(None, str(exc), "NWN Movable Panels", 16)
        sys.exit(1)
