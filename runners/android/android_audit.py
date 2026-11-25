#!/usr/bin/env python3
"""Measured Android UI checks on the current screen (PXD ui-quality-auditor).

  python android_audit.py --out measurements/android-home.json [--screen Home] [--shot screenshots/before/home.png]
  python android_audit.py --xml dump.xml --density 2.625 --width 1080 --height 2400 --out x.json   (offline)

Checks (candidates, to be confirmed on the screenshot):
  small_targets           clickable bounds under 48x48dp (Material) — WCAG 2.5.8 floor is 24 CSS px
  unlabelled_controls     clickable with no text/content-desc in itself or its children
  offscreen_text          text node extending past the screen edge
  overlapping_clickables  two clickables whose bounds overlap more than 30% of the smaller one
Needs adb (env ADB or Android SDK platform-tools) unless --xml is given.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def adb_path():
    if os.environ.get("ADB"):
        return os.environ["ADB"]
    for base in [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"),
                 os.path.expanduser("~/Library/Android/sdk"), os.path.expanduser("~/Android/Sdk")]:
        if base:
            exe = Path(base) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
            if exe.exists():
                return str(exe)
    return shutil.which("adb") or "adb"


def adb(*args, binary=False):
    serial = os.environ.get("PXD_ANDROID_SERIAL")
    cmd = [adb_path()] + (["-s", serial] if serial else []) + list(args)
    out = subprocess.run(cmd, capture_output=True, timeout=30, check=True).stdout
    return out if binary else out.decode("utf-8", "replace")


PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])


class NotIdle(RuntimeError):
    """uiautomator could not read the screen (it never went idle: videos or animations)."""


def clean_png(data):
    """screencap output as a PNG. On devices with several displays (foldables) adb prints a
    text warning before the image; anything before the PNG signature is dropped."""
    at = data.find(PNG_SIGNATURE)
    if at < 0:
        raise RuntimeError("screencap returned no PNG: " + data[:200].decode("utf-8", "replace").strip())
    return data[at:]


def dump_succeeded(output):
    """uiautomator prints 'UI hierchary dumped to: ...' on success and 'ERROR: could not get
    idle state.' when the screen keeps moving; in the second case it writes no file."""
    text = (output or "").lower()
    return "dumped to" in text and "error" not in text


def read_ui(path="/sdcard/pxd-audit.xml"):
    """Fresh dump of the current screen, never a file left over from an earlier dump."""
    serial = os.environ.get("PXD_ANDROID_SERIAL")
    base = [adb_path()] + (["-s", serial] if serial else [])
    subprocess.run(base + ["shell", "rm", "-f", path], capture_output=True, timeout=30)
    r = subprocess.run(base + ["shell", "uiautomator", "dump", path], capture_output=True, timeout=60)
    output = (r.stdout + r.stderr).decode("utf-8", "replace")
    if not dump_succeeded(output):
        raise NotIdle(output.strip() or "uiautomator dump failed")
    xml_text = adb("exec-out", "cat", path)
    if "<hierarchy" not in xml_text:
        raise NotIdle("uiautomator wrote no hierarchy")
    return xml_text


def parse_bounds(s):
    m = re.match(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", s or "")
    return tuple(map(int, m.groups())) if m else None


def audit(xml_text, density, width, height):
    root = ET.fromstring(xml_text)
    parent = {c: p for p in root.iter() for c in p}
    nodes = [n for n in root.iter("node") if parse_bounds(n.get("bounds"))]
    checks = {"small_targets": [], "unlabelled_controls": [], "offscreen_text": [], "overlapping_clickables": []}

    def label_of(n):
        if n.get("text") or n.get("content-desc"):
            return n.get("text") or n.get("content-desc")
        for d in n.iter("node"):
            if d.get("text") or d.get("content-desc"):
                return d.get("text") or d.get("content-desc")
        return ""

    def info(n, extra=None):
        x1, y1, x2, y2 = parse_bounds(n.get("bounds"))
        d = {"text": n.get("text", ""), "desc": n.get("content-desc", ""), "id": (n.get("resource-id") or "").split("/")[-1],
             "class": (n.get("class") or "").split(".")[-1], "bounds": n.get("bounds"),
             "dp": f"{round((x2 - x1) / density)}x{round((y2 - y1) / density)}dp"}
        d.update(extra or {})
        return d

    clickables = []
    for n in nodes:
        x1, y1, x2, y2 = parse_bounds(n.get("bounds"))
        w, h = x2 - x1, y2 - y1
        if w <= 0 or h <= 0:
            continue
        clickable = n.get("clickable") == "true" and n.get("enabled") != "false"
        if clickable:
            clickables.append((n, (x1, y1, x2, y2)))
            if w / density < 48 or h / density < 48:
                # a small view inside a larger clickable parent is fine
                p = parent.get(n)
                covered = False
                while p is not None and p.tag == "node":
                    pb = parse_bounds(p.get("bounds"))
                    if p.get("clickable") == "true" and pb and (pb[2] - pb[0]) / density >= 48 and (pb[3] - pb[1]) / density >= 48:
                        covered = True
                        break
                    p = parent.get(p)
                if not covered:
                    checks["small_targets"].append(info(n, {"hard": w / density < 24 or h / density < 24}))
            if not label_of(n):
                checks["unlabelled_controls"].append(info(n))
        if n.get("text") and (x2 > width + 2 or x1 < -2 or (y2 > height + 2 and y1 < height)):
            checks["offscreen_text"].append(info(n))
    for i in range(len(clickables)):
        for j in range(i + 1, len(clickables)):
            (a, ab), (b, bb) = clickables[i], clickables[j]
            if a in b.iter() or b in a.iter():
                continue
            ix = max(0, min(ab[2], bb[2]) - max(ab[0], bb[0]))
            iy = max(0, min(ab[3], bb[3]) - max(ab[1], bb[1]))
            smaller = min((ab[2] - ab[0]) * (ab[3] - ab[1]), (bb[2] - bb[0]) * (bb[3] - bb[1]))
            if smaller and ix * iy / smaller > 0.3:
                checks["overlapping_clickables"].append(info(a, {"overlaps": b.get("bounds")}))
    return {"density": density, "screen_px": [width, height], "node_count": len(nodes),
            "clickable_count": len(clickables), "checks": checks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--screen", default="android")
    ap.add_argument("--shot", help="also save a screenshot to this path")
    ap.add_argument("--xml", help="offline: uiautomator XML file")
    ap.add_argument("--density", type=float)
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    a = ap.parse_args()
    not_idle = None
    if a.xml:
        xml_text = Path(a.xml).read_text(encoding="utf-8")
        density, width, height = a.density or 1.0, a.width or 1080, a.height or 2400
    else:
        try:
            xml_text = read_ui()
        except NotIdle as e:
            xml_text, not_idle = None, str(e)
        dm = adb("shell", "wm", "density")
        m = re.search(r"Override density: (\d+)", dm) or re.search(r"Physical density: (\d+)", dm)
        density = int(m.group(1)) / 160 if m else 1.0
        sz = adb("shell", "wm", "size")
        m = re.search(r"Override size: (\d+)x(\d+)", sz) or re.search(r"Physical size: (\d+)x(\d+)", sz)
        width, height = (int(m.group(1)), int(m.group(2))) if m else (1080, 2400)
        if a.shot:
            Path(a.shot).parent.mkdir(parents=True, exist_ok=True)
            Path(a.shot).write_bytes(clean_png(adb("exec-out", "screencap", "-p", binary=True)))
    if not_idle is not None:
        # Say so instead of measuring: an old dump would describe a different screen.
        res = {"density": density, "screen_px": [width, height], "measurable": False,
               "reason": "screen never went idle (playing video or animation); uiautomator could not read it: " + not_idle,
               "node_count": 0, "clickable_count": 0,
               "checks": {"small_targets": [], "unlabelled_controls": [], "offscreen_text": [], "overlapping_clickables": []}}
    else:
        res = audit(xml_text, density, width, height)
        res["measurable"] = True
    res["screen"] = a.screen
    if a.shot:
        res["screenshot"] = a.shot
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    if not res["measurable"]:
        print(f"{a.screen}: NOT MEASURED - {res['reason']}")
        sys.exit(3)
    counts = {k: len(v) for k, v in res["checks"].items()}
    print(f"{a.screen}: {res['clickable_count']} clickables, " + ", ".join(f"{k} {v}" for k, v in counts.items()))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"adb failed: {e.stderr.decode('utf-8', 'replace') if e.stderr else e}")
