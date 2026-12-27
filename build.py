"""Build the Windows release and checksum from a clean staging folder."""

import hashlib
import importlib.metadata as metadata
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
NAME = "NWNMovablePanels"
VERSION = "1.1.0"


def main():
    if sys.platform != "win32" or platform.machine() != "AMD64" or sys.maxsize < 2**32:
        raise SystemExit("Use Windows x64 and 64-bit Python.")
    subprocess.run([sys.executable, "-B", "tests.py"], cwd=ROOT, check=True)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--clean",
                "--windowed",
                "--onedir",
                "--name",
                NAME,
                "--distpath",
                stage,
                "--workpath",
                stage / "build",
                "--specpath",
                stage,
                ROOT / "addon.py",
            ],
            cwd=ROOT,
            check=True,
        )
        app = stage / NAME
        for item in ("Enable.cmd", "Disable.cmd", "autostart.ps1", "README.md"):
            shutil.copyfile(ROOT / item, app / item)
        shutil.copytree(ROOT / "docs" / "screenshots", app / "docs" / "screenshots")
        notices = app / "licenses"
        notices.mkdir()
        shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python.txt")
        for dep, file in [
            ("pyinstaller", "COPYING.txt"),
            ("packaging", "LICENSE.APACHE"),
        ]:
            dist = metadata.distribution(dep)
            path = next(
                p for p in dist.files if p.name == file and ".dist-info" in str(p)
            )
            shutil.copyfile(dist.locate_file(path), notices / file)
        (notices / "NOTICE.txt").write_text(
            "Python and libffi notices are in Python.txt. PyInstaller bootloader terms "
            "are in COPYING.txt. This distribution includes OpenSSL 3 libraries from "
            "CPython under Apache License 2.0 (LICENSE.APACHE). Copyright The OpenSSL "
            "Project Authors. Windows runtime components belong to Microsoft.\n",
            encoding="utf-8",
        )
        archive = stage / f"{NAME}-{VERSION}-Windows-x64.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for path in sorted(app.rglob("*")):
                if path.is_file():
                    z.write(path, path.relative_to(stage))
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise RuntimeError("ZIP integrity failure")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.replace(out / archive.name)
        (out / "SHA256SUMS.txt").write_text(
            f"{digest}  {archive.name}\n", encoding="ascii"
        )
        shutil.copyfile(ROOT / "RELEASE.md", out / "RELEASE.md")
        print(archive.name, digest)


if __name__ == "__main__":
    main()
