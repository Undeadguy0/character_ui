#!/usr/bin/env python3
"""HTML -> PNG with whatever headless browser exists. Graceful: exits 3 (and says so) when none is available.

usage: screenshot.py page.html out.png [--width 1600] [--scale 1] [--wait 1500] [--selector CSS]
Order tried: python playwright (chromium) -> `google-chrome|chromium|chromium-browser|chrome` --headless.
No browser? Tell the user to open the .html file in a browser; nothing else depends on the PNG.
"""

import argparse, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path


def via_playwright(src, out, width, scale, wait, selector):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False
    try:
        with sync_playwright() as p:
            b = None
            for kw in (
                {},
                {"channel": "chrome"},
                {"executable_path": find_chrome()} if find_chrome() else None,
            ):
                if kw is None:
                    continue
                try:
                    b = p.chromium.launch(**kw)
                    break
                except Exception:
                    continue
            if b is None:
                return False
            pg = b.new_page(
                viewport={"width": width, "height": 900}, device_scale_factor=scale
            )
            pg.goto(Path(src).resolve().as_uri(), wait_until="load")
            try:
                pg.wait_for_load_state("networkidle", timeout=8000)
            except Exception:
                pass
            pg.evaluate("document.fonts && document.fonts.ready")
            pg.wait_for_timeout(wait)
            if selector:
                pg.locator(selector).first.screenshot(path=str(out))
            else:
                pg.screenshot(path=str(out), full_page=True)
            b.close()
        return True
    except Exception as e:
        print("playwright failed:", str(e).splitlines()[0][:200], file=sys.stderr)
        return False


def find_chrome():
    for n in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "chrome",
        "brave-browser",
        "microsoft-edge",
    ):
        p = shutil.which(n)
        if p:
            return p
    return None


def via_chrome(src, out, width, scale, wait):
    # best-effort fallback: on some boxes chrome CLI --screenshot hangs (dbus/gpu); we time out and report NO_HEADLESS_BROWSER
    chrome = find_chrome()
    if not chrome:
        return False
    uri = Path(src).resolve().as_uri()
    prof = tempfile.mkdtemp(prefix="shot-")
    base = [
        chrome,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--user-data-dir={prof}",
        f"--force-device-scale-factor={scale}",
    ]
    budget = str(max(wait, 1500) + 3000)
    try:
        r = subprocess.run(
            base
            + [
                f"--window-size={width},900",
                f"--virtual-time-budget={budget}",
                "--dump-dom",
                uri,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        m = re.search(r'name="page-height"\s+content="(\d+)"', r.stdout) or re.search(
            r'content="(\d+)"\s+name="page-height"', r.stdout
        )
        h = int(m.group(1)) if m else 4000
        subprocess.run(
            base
            + [
                f"--window-size={width},{h + 8}",
                f"--virtual-time-budget={budget}",
                f"--screenshot={out}",
                uri,
            ],
            capture_output=True,
            text=True,
            timeout=45,
        )
        return Path(out).exists()
    except Exception as e:
        print("chrome failed:", e, file=sys.stderr)
        return False
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--wait", type=int, default=1500)
    ap.add_argument("--selector")
    a = ap.parse_args()
    if via_playwright(a.html, a.out, a.width, a.scale, a.wait, a.selector) or (
        not a.selector and via_chrome(a.html, a.out, a.width, a.scale, a.wait)
    ):
        print("wrote", a.out)
        return 0
    print(
        "NO_HEADLESS_BROWSER: could not render a PNG (install chromium or `pip install playwright && playwright install chromium`). Open the .html in a browser instead."
    )
    return 3


if __name__ == "__main__":
    sys.exit(main())
