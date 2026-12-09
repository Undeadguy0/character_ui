"""IR -> FigCraft command script (JSON array of {command, params}) -> `figcraft-cli run` -> .figcraft + PNG.

Notes learned the hard way:
* the script file must live inside --automation-write-root, and so must --out;
* inside a script a parent is referenced by numeric id; ids are assigned 2, 3, 4... in creation order, so we predict them and
  verify against the result lines (a mismatch aborts with a clear error);
* fills take plain colours: "#RRGGBB" or "#RRGGBBAA" (alpha in the last byte), or {type: linearGradient, stops, from, to}.
"""

import json, re, shutil, subprocess, sys
from pathlib import Path
from _lib import die
from _ir import ICONS
from _model import font_family

WEIGHT = {
    300: "Light",
    400: "Regular",
    500: "Medium",
    600: "SemiBold",
    700: "Bold",
    800: "ExtraBold",
}


def scale_path(d, k):
    out = []
    cmd = None
    idx = 0
    for t in re.findall(r"[MLCQHVZmlcqhvz]|-?\d*\.?\d+", d):
        if t.isalpha():
            cmd = t
            idx = 0
            out.append(t)
            continue
        v = float(t) * k
        idx += 1
        out.append(f"{v:.2f}")
    return " ".join(out)


def have_figcraft():
    return shutil.which("figcraft-cli") is not None


def have_vectorcraft():
    return shutil.which("vectorcraft-cli") is not None


def installed_families():
    try:
        r = subprocess.run(
            ["fc-list", ":", "family"], capture_output=True, text=True, timeout=20
        )
        fam = set()
        for line in r.stdout.splitlines():
            for f in line.split(","):
                fam.add(f.strip().lower())
        return fam
    except Exception:
        return None


class FigScript:
    def __init__(self, fallback_font="Inter"):
        self.steps = []
        self.next = 2
        self.expect = []
        self.fallback = fallback_font
        self.fams = installed_families()
        self.warned = set()

    def _family(self, name):
        if self.fams is not None and name.lower() not in self.fams:
            if name not in self.warned:
                print(
                    f"  warning: font '{name}' is not installed; FigCraft would substitute it. Using '{self.fallback}' in the .figcraft (install the font and rerun for a faithful render)",
                    file=sys.stderr,
                )
                self.warned.add(name)
            return self.fallback
        return name

    def _step(self, command, params, creates=True):
        self.steps.append({"command": command, "params": params})
        if creates:
            self.expect.append((len(self.steps) - 1, self.next))
            self.next += 1
            return self.next - 1

    def _props(self, p, kind):
        pr = {}
        fill = p.get("fill")
        if kind in ("frame", "rect", "ellipse"):
            pr["fills"] = [] if fill is None else [fill]
            if p.get("radius") and kind != "ellipse":
                pr["cornerRadius"] = p["radius"]
            if p.get("stroke"):
                pr.update(
                    strokes=[p["stroke"]], strokeWeight=p["sw"], strokeAlign="inside"
                )
            if p.get("shadow"):
                c, y, b = p["shadow"]
                pr["effects"] = [
                    {
                        "type": "dropShadow",
                        "color": c,
                        "offset": [0, y],
                        "radius": b,
                        "spread": 0,
                    }
                ]
            if p.get("clip"):
                pr["clip"] = True
            elif kind == "frame":
                pr["clip"] = False
        if p.get("opacity", 1) != 1:
            pr["opacity"] = p["opacity"]
        return pr

    def emit(self, n, parent=None, theme=None):
        k, p = n.kind, n.p
        if k in ("frame", "rect", "ellipse"):
            cmd = {
                "frame": "frame.create",
                "rect": "shape.rectangle",
                "ellipse": "shape.ellipse",
            }[k]
            prm = {
                "x": round(n.x, 2),
                "y": round(n.y, 2),
                "width": round(n.w, 2),
                "height": round(n.h, 2),
                "name": p.get("name", k)[:60],
                "props": self._props(p, k),
                "select": False,
            }
            if parent is not None:
                prm["parent"] = parent
            me = self._step(cmd, prm)
            for kid in n.kids:
                self.emit(kid, me, theme)
        elif k == "text":
            th = p.get("theme") or theme
            fam = self._family(font_family(th, p["font"])) if th else self.fallback
            pr = {
                "fontFamily": fam,
                "fontStyle": "Italic"
                if p.get("italic")
                else WEIGHT.get(p["weight"], "Regular"),
                "fontSize": p["size"],
                "fills": [p["color"]],
                "textAlign": p["align"],
                "lineHeight": p["lh"],
                "letterSpacing": p["ls"],
            }
            if p.get("upper"):
                pr["textCase"] = "upper"
            if p.get("opacity", 1) != 1:
                pr["opacity"] = p["opacity"]
            prm = {
                "text": p["s"],
                "x": round(n.x, 2),
                "y": round(n.y, 2),
                "name": p["name"][:60],
                "props": pr,
                "select": False,
            }
            if parent is not None:
                prm["parent"] = parent
            if not p["autow"]:
                prm["width"] = round(n.w, 2)
                if p["wrap"]:
                    pr["textAutoResize"] = "height"
                    pr["maxLines"] = p["lines"]
                else:
                    pr["textAutoResize"] = "truncate"
                    pr["maxLines"] = 1
            self._step("text.create", prm)
        elif k == "icon":
            spec = ICONS[p["icon"]]
            kk = n.w / 24.0
            sw = p["sw"] * (1.5 if spec.get("thick") else 1)
            prm = {
                "x": round(n.x, 2),
                "y": round(n.y, 2),
                "width": n.w,
                "height": n.h,
                "name": n.p["name"],
                "props": {"fills": [], "clip": False},
                "select": False,
            }
            if parent is not None:
                prm["parent"] = parent
            me = self._step("frame.create", prm)
            st = {
                "fills": [],
                "strokes": [p["color"]],
                "strokeWeight": sw,
                "strokeCap": "round",
                "strokeJoin": "round",
            }
            for d in spec.get("p", []):
                self._step(
                    "vector.create",
                    {
                        "path": scale_path(d, kk),
                        "name": "path",
                        "parent": me,
                        "props": st,
                        "select": False,
                        "x": 0,
                        "y": 0,
                    },
                )
            for cx, cy, r in spec.get("c", []):
                self._step(
                    "shape.ellipse",
                    {
                        "x": (cx - r) * kk,
                        "y": (cy - r) * kk,
                        "width": 2 * r * kk,
                        "height": 2 * r * kk,
                        "name": "c",
                        "parent": me,
                        "props": st,
                        "select": False,
                    },
                )
        else:
            raise ValueError(k)

    def add_sheet(self, node, theme, bg="#ECEAE5", margin=60, name="sheet"):
        """Wrap the root sheet node into a background frame (margin around) and emit everything."""
        from _ir import frame

        root = frame(0, 0, node.w + 2 * margin, node.h + 2 * margin, fill=bg, name=name)
        node.x += margin
        node.y += margin
        root.add(node)
        self.emit(root, None, theme)

    def write(self, path):
        Path(path).write_text(
            json.dumps(self.steps, ensure_ascii=False), encoding="utf-8"
        )


def run_figcraft(script: FigScript, outdir, name, png_scale=1.0, keep_script=False):
    """Runs the script; returns (figcraft_path, png_path)."""
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    sp = outdir / f"{name}.script.json"
    fp = outdir / f"{name}.figcraft"
    pp = outdir / f"{name}.png"
    script.write(sp)
    r = subprocess.run(
        [
            "figcraft-cli",
            "run",
            str(sp),
            "--out",
            str(fp),
            "--automation-write-root",
            str(outdir),
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        die(f"figcraft-cli run failed:\n{r.stderr[-2000:]}\n{r.stdout[-1000:]}")
    res = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]
    bad = [x for x in res if not x.get("ok")]
    if bad:
        die("figcraft step failed: " + json.dumps(bad[0])[:800])
    for step, pid in script.expect:
        got = res[step]["result"].get("id")
        if got != pid:
            die(
                f"id prediction mismatch at step {step} ({script.steps[step]['command']}): expected {pid}, FigCraft returned {got}. Document was not empty or FigCraft changed id allocation."
            )
    r2 = subprocess.run(
        [
            "figcraft-cli",
            "render",
            str(fp),
            "--out",
            str(pp),
            "--scale",
            str(png_scale),
        ],
        capture_output=True,
        text=True,
    )
    if r2.returncode != 0:
        die(f"figcraft-cli render failed:\n{r2.stderr[-1500:]}")
    if not keep_script:
        sp.unlink()
    return fp, pp
