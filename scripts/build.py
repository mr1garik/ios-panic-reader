# -*- coding: utf-8 -*-
"""Сборка программы PyInstaller'ом — одна команда для Windows (exe) и Mac (.app).

  python scripts/build.py                         → dist/iOSPanicReader.exe или dist/iOSPanicReader.app
  python scripts/build.py --dist dist-next --version 9.9.9   → тестовая сборка с другим номером версии
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # корень проекта
APP = os.path.join(HERE, "app")
MODULES = ["gui", "webui", "views", "screen", "backup", "core", "device", "knowledge_base", "history", "report_pdf", "updater",
           "i18n", "themes", "winint"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", default="dist")
    ap.add_argument("--version", help="подменить номер версии в сборке (для тестов обновления)")
    a = ap.parse_args()

    work = tempfile.mkdtemp(prefix="iospr-build-")
    version_file = os.path.join(HERE, "VERSION")
    if a.version:
        version_file = os.path.join(work, "VERSION")
        with open(version_file, "w", encoding="utf-8") as f:
            f.write(a.version)

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--name", "iOSPanicReader",
           "--distpath", a.dist, "--workpath", os.path.join(work, "build"), "--specpath", work,
           "--collect-all", "pymobiledevice3", "--collect-all", "reportlab", "--collect-data", "certifi",
           "--add-data", f"{version_file}{os.pathsep}.",
           "--add-data", f"{os.path.join(APP, 'errors_db.json')}{os.pathsep}.",
           "--add-data", f"{os.path.join(APP, 'translations.json')}{os.pathsep}.",
           "--add-data", f"{os.path.join(HERE, 'assets', 'icon_256.png')}{os.pathsep}assets",
           "--add-data", f"{os.path.join(HERE, 'assets', 'donate_qr.png')}{os.pathsep}assets",
           "--add-data", f"{os.path.join(APP, 'web')}{os.pathsep}web",       # новый интерфейс
           "--collect-all", "webview"]
    if sys.platform == "win32":
        cmd += ["--collect-all", "clr_loader", "--collect-all", "pythonnet", "--hidden-import", "clr",
                "--hidden-import", "pystray._win32"]          # значок в трее
    for m in MODULES:
        cmd += ["--hidden-import", m]
    if sys.platform == "win32":
        cmd += ["--onefile", "--noconsole", "--icon", os.path.join(HERE, "assets", "icon.ico"), "--paths", APP]
    elif sys.platform == "darwin":
        cmd += ["--windowed", "--icon", os.path.join(HERE, "assets", "icon.icns"),
                "--osx-bundle-identifier", "com.mr1garik.iospanicreader"]
    cmd += ["--paths", APP]
    cmd.append(os.path.join(APP, "ios_panic_reader.py"))
    print(" ".join(cmd))
    try:
        subprocess.run(cmd, check=True, cwd=HERE)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
