#!/usr/bin/env python3
"""Phase 2 previews from the chosen palette.json: components (all variants x states, colours, type) and screen states.

usage: build_previews.py palette.json [--content content.json] [-o OUTDIR] [--backend auto|figcraft|html|both] [--offline] [--no-png]
  writes components.html / states.html (+ .png) and/or components.figcraft / states.figcraft (+ .png)
"""

import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _lib import *
from _model import *
from _ir import *
from _sheets import components_sheet, states_sheet
import _backend_html as bh


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("palette")
    ap.add_argument("--content")
    ap.add_argument("-o", "--out", default=".")
    ap.add_argument(
        "--backend", default="auto", choices=["auto", "figcraft", "html", "both"]
    )
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--scale", type=float, default=0.5)
    a = ap.parse_args()
    pal = Palette.load(a.palette)
    content = load_content(a.content)
    themes = themes_from_palette(pal, content)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    from _backend_fig import have_figcraft

    be = (
        a.backend
        if a.backend != "auto"
        else ("figcraft" if have_figcraft() else "html")
    )
    print(f"backend: {be}")
    sheets = {
        "components": lambda: components_sheet(pal, content, themes),
        "states": lambda: states_sheet(
            pal, content, themes, f"{pal.meta.get('name', '')} · состояния"
        ),
    }
    F = pal.fonts()
    gspecs = [
        f.get("googleSpec") or (f["family"].replace(" ", "+") + ":wght@400;500;600;700")
        for f in F.values()
    ]
    for name, build in sheets.items():
        if be in ("figcraft", "both"):
            from _backend_fig import FigScript, run_figcraft

            node = build()
            fs = FigScript()
            fs.add_sheet(
                node, themes["light"], name=f"{pal.meta.get('name', '')} {name}"
            )
            fp, pp = run_figcraft(
                fs, out, name if be == "figcraft" else name + "-fig", a.scale
            )
            print("wrote", fp)
            print("wrote", pp)
        if be in ("html", "both"):
            node = build()
            body = f'<div class="wrap">{bh.fitbox(node, themes["light"])}</div>'
            p = out / f"{name}.html"
            p.write_text(
                bh.page(
                    f"{pal.meta.get('name', '')} {name}",
                    body,
                    bh.fonts_link(gspecs, a.offline),
                ),
                encoding="utf-8",
            )
            print("wrote", p)
            if not a.no_png:
                import subprocess

                r = subprocess.run(
                    [
                        sys.executable,
                        str(Path(__file__).parent / "screenshot.py"),
                        str(p),
                        str(out / (name + ("-html" if be == "both" else "") + ".png")),
                        "--width",
                        "2000",
                    ],
                    capture_output=True,
                    text=True,
                )
                print(r.stdout.strip() or r.stderr.strip())


if __name__ == "__main__":
    main()
