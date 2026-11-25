#!/usr/bin/env python3
"""Run the vendored ui-ux-audit uicheck.py in Python UTF-8 mode.

The vendored script (kept unmodified, MIT) writes JSON with the platform default encoding,
which fails on non-UTF-8 Windows locales (e.g. cp949 on Korean Windows). This wrapper re-runs
it with `-X utf8` and passes all arguments through:

  python runners/web/uicheck.py PAGE --json out.json --shots DIR [--widths 360,768,1280] [--dark]
"""
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "vendor" / "ui-ux-audit" / "uicheck.py"

if __name__ == "__main__":
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", str(SCRIPT), *sys.argv[1:]]))
