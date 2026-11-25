#!/usr/bin/env python3
"""Render pages or HTML prototypes to PNG evidence with Playwright (Chromium).

  python render.py PAGE --out DIR [--widths 360,768,1280] [--height 900] [--name before-home]
                         [--full] [--console LOGFILE] [--clicks "text=Start,text=Next"]

PAGE: http(s) URL or local .html file. --clicks runs a short scripted path (comma-separated
Playwright selectors) and screenshots after each step: used to capture a prototype flow for
design/compare, never to drive a blind synthetic user (that goes through the Playwright MCP).
Prints one JSON line per file written.
"""
import argparse
import json
import sys
from pathlib import Path


def to_url(page):
    if page.startswith(("http://", "https://", "file://")):
        return page
    return Path(page).resolve().as_uri()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--out", required=True)
    ap.add_argument("--widths", default="360,768,1280")
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--name", default="page")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--console")
    ap.add_argument("--clicks", default="")
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Python Playwright missing: pip install playwright && python -m playwright install chromium")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    logs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in [int(x) for x in a.widths.split(",") if x]:
            ctx = b.new_context(viewport={"width": w, "height": a.height}, reduced_motion="reduce")
            pg = ctx.new_page()
            pg.on("console", lambda m, w=w: logs.append({"width": w, "type": m.type, "text": m.text}))
            pg.on("pageerror", lambda e, w=w: logs.append({"width": w, "type": "pageerror", "text": str(e)}))
            pg.goto(to_url(a.page))
            pg.wait_for_timeout(400)
            f = out / f"{a.name}_{w}.png"
            pg.screenshot(path=str(f), full_page=a.full)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            print(json.dumps({"file": str(f), "width": w, "step": 0, "overflow_px": max(0, sw - w)}))
            for i, sel in enumerate([s for s in a.clicks.split(",") if s.strip()], 1):
                try:
                    pg.click(sel.strip(), timeout=3000)
                    pg.wait_for_timeout(300)
                    f = out / f"{a.name}_{w}_step{i}.png"
                    pg.screenshot(path=str(f), full_page=a.full)
                    sw = pg.evaluate("document.documentElement.scrollWidth")
                    print(json.dumps({"file": str(f), "width": w, "step": i, "selector": sel, "overflow_px": max(0, sw - w)}))
                except Exception as e:  # record, never hide
                    print(json.dumps({"error": str(e).splitlines()[0], "width": w, "step": i, "selector": sel}))
                    break
            ctx.close()
        b.close()
    if a.console:
        Path(a.console).write_text(json.dumps(logs, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
