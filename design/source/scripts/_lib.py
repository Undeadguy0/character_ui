"""Shared helpers (python3 stdlib only): colour maths, WCAG contrast, palette.json loading/resolution."""

import json, re, sys, colorsys
from pathlib import Path

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def die(msg, code=2):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"file not found: {path}")
    except json.JSONDecodeError as e:
        die(f"{path}: invalid JSON: {e}")


# ---------- colour ----------
def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb2hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def mix(a, b, t):
    """t=0 -> a, t=1 -> b (hex strings)."""
    ra, rb = hex2rgb(a), hex2rgb(b)
    return rgb2hex([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h):
    r, g, b = hex2rgb(h)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def srgb_components(h):
    return [round(c / 255, 4) for c in hex2rgb(h)]


def adjust_to_contrast(fg, bg, need):
    """Move fg lightness away from bg until contrast >= need. Returns hex (or fg if already ok)."""
    if contrast(fg, bg) >= need:
        return fg
    r, g, b = [c / 255 for c in hex2rgb(fg)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    direction = -1 if luminance(bg) > 0.4 else 1
    for _ in range(200):
        l = min(1, max(0, l + direction * 0.005))
        cand = rgb2hex([c * 255 for c in colorsys.hls_to_rgb(h, l, s)])
        if contrast(cand, bg) >= need:
            return cand
    return "#000000" if direction < 0 else "#FFFFFF"


# ---------- palette.json ----------
M3_REQUIRED = [
    "primary",
    "onPrimary",
    "primaryContainer",
    "onPrimaryContainer",
    "secondary",
    "onSecondary",
    "secondaryContainer",
    "onSecondaryContainer",
    "tertiary",
    "onTertiary",
    "tertiaryContainer",
    "onTertiaryContainer",
    "error",
    "onError",
    "errorContainer",
    "onErrorContainer",
    "background",
    "onBackground",
    "surface",
    "onSurface",
    "surfaceVariant",
    "onSurfaceVariant",
    "outline",
    "outlineVariant",
    "inverseSurface",
    "inverseOnSurface",
    "inversePrimary",
    "scrim",
    "surfaceTint",
]
# optional roles and what they default to when missing
M3_OPTIONAL_DEFAULT = {
    "surfaceBright": "surface",
    "surfaceDim": "surface",
    "surfaceContainerLowest": "surface",
    "surfaceContainerLow": "surface",
    "surfaceContainer": "surface",
    "surfaceContainerHigh": "surfaceVariant",
    "surfaceContainerHighest": "surfaceVariant",
}
M3_ALL = M3_REQUIRED + list(M3_OPTIONAL_DEFAULT)
MODES = ("light", "dark")


class Palette:
    """Loads palette.json, validates it and resolves references like 'teal.40' to hex."""

    def __init__(self, data):
        self.d = data
        self.meta = data.get("meta", {})
        self.prim = data.get("primitives", {})
        self.validate()
        self.sem = {m: self._resolve_sem(m) for m in MODES}
        self.ext = {
            m: {
                k: (self.ref(v[0]), self.ref(v[1]))
                for k, v in data.get("extended", {}).get(m, {}).items()
            }
            for m in MODES
        }
        self.extra = {
            m: {k: self.ref(v) for k, v in data.get("extra", {}).get(m, {}).items()}
            for m in MODES
        }

    @classmethod
    def load(cls, path):
        return cls(load_json(path))

    def ref(self, r):
        if isinstance(r, str) and HEX_RE.match(r):
            return r.upper()
        try:
            g, s = r.split(".", 1)
            return self.prim[g][s].upper()
        except Exception:
            die(
                f"cannot resolve colour reference {r!r}: use '#RRGGBB' or '<group>.<step>' from primitives"
            )

    def validate(self):
        errs = []
        for g, steps in self.prim.items():
            for s, v in steps.items():
                if not HEX_RE.match(v):
                    errs.append(f"primitives.{g}.{s}: {v!r} is not #RRGGBB")
                if "." in s or "." in g:
                    errs.append(f"primitives.{g}.{s}: names must not contain '.'")
        sem = self.d.get("semantic", {})
        for m in MODES:
            if m not in sem:
                errs.append(f"semantic.{m} missing")
                continue
            miss = [r for r in M3_REQUIRED if r not in sem[m]]
            if miss:
                errs.append(f"semantic.{m} missing roles: {', '.join(miss)}")
        if errs:
            die("palette.json invalid:\n  - " + "\n  - ".join(errs))

    def _resolve_sem(self, m):
        raw = self.d["semantic"][m]
        out = {}
        for k in M3_REQUIRED:
            out[k] = self.ref(raw[k])
        for k, dflt in M3_OPTIONAL_DEFAULT.items():
            out[k] = self.ref(raw[k]) if k in raw else out[dflt]
        return out

    def all_colors(self, m):
        """name -> hex for every addressable colour in mode m (semantic, extra, extended fg + Container)."""
        c = dict(self.sem[m])
        c.update(self.extra[m])
        for k, (fg, bg) in self.ext[m].items():
            c[k] = fg
            c[k + "Container"] = bg
        return c

    # ---- typography / shape / spacing / motion with defaults ----
    def fonts(self):
        f = self.d.get("typography", {}).get("fonts", {})
        out = {
            "sans": {
                "family": "Inter",
                "fallback": "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
            },
            "mono": {
                "family": "JetBrains Mono",
                "fallback": "ui-monospace, SFMono-Regular, Menlo, monospace",
            },
        }
        for k, v in f.items():
            out.setdefault(k, {}).update(v)
        return out

    def type_scale(self):
        s = dict(DEFAULT_SCALE)
        s.update(
            {
                k: tuple(v)
                for k, v in self.d.get("typography", {}).get("scale", {}).items()
            }
        )
        return s

    def radius(self):
        r = dict(DEFAULT_RADIUS)
        r.update(self.d.get("shape", {}).get("radius", {}))
        return r

    def spacing(self):
        s = dict(DEFAULT_SPACE)
        s.update(self.d.get("spacing", {}).get("scale", {}))
        return s

    def motion(self):
        m = self.d.get("motion", {})
        return {
            "duration": {**DEFAULT_DUR, **m.get("duration", {})},
            "easing": {**DEFAULT_EASE, **m.get("easing", {})},
        }

    def elevation(self):
        e = dict(DEFAULT_ELEV)
        e.update(self.d.get("elevation", {}))
        return e


# role: (size, line-height, weight, letter-spacing, family) ; family 'sans' | 'mono'
DEFAULT_SCALE = {
    "displayLarge": (57, 64, 400, -0.25, "sans"),
    "displayMedium": (45, 52, 400, 0, "sans"),
    "displaySmall": (36, 44, 400, 0, "sans"),
    "headlineLarge": (32, 40, 600, 0, "sans"),
    "headlineMedium": (28, 36, 600, 0, "sans"),
    "headlineSmall": (24, 32, 600, 0, "sans"),
    "titleLarge": (22, 28, 600, 0, "sans"),
    "titleMedium": (16, 24, 600, 0.15, "sans"),
    "titleSmall": (14, 20, 600, 0.1, "sans"),
    "bodyLarge": (16, 24, 400, 0.5, "sans"),
    "bodyMedium": (14, 20, 400, 0.25, "sans"),
    "bodySmall": (12, 16, 400, 0.4, "sans"),
    "labelLarge": (14, 20, 600, 0.1, "sans"),
    "labelMedium": (12, 16, 600, 0.5, "sans"),
    "labelSmall": (11, 16, 500, 0.5, "sans"),
    "monoBody": (13, 18, 400, 0, "mono"),
    "monoLabel": (12, 16, 400, 0, "mono"),
}
DEFAULT_RADIUS = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 28, "full": 9999}
DEFAULT_SPACE = {
    "none": 0,
    "xxs": 2,
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 20,
    "xxl": 24,
    "xxxl": 32,
    "huge": 48,
}
DEFAULT_DUR = {
    "short1": 50,
    "short2": 100,
    "short3": 150,
    "short4": 200,
    "medium1": 250,
    "medium2": 300,
    "medium3": 350,
    "medium4": 400,
    "long1": 450,
    "long2": 500,
}
DEFAULT_EASE = {
    "standard": [0.2, 0, 0, 1],
    "standardDecelerate": [0, 0, 0, 1],
    "standardAccelerate": [0.3, 0, 1, 1],
    "emphasizedDecelerate": [0.05, 0.7, 0.1, 1],
    "emphasizedAccelerate": [0.3, 0, 0.8, 0.15],
}
DEFAULT_ELEV = {
    "level0": 0,
    "level1": 1,
    "level2": 3,
    "level3": 6,
    "level4": 8,
    "level5": 12,
}

# default component-token mapping: component.<name>.<part> -> semantic role (overridable via palette.json "components")
DEFAULT_COMPONENTS = {
    "button.primary": {"bg": "primary", "fg": "onPrimary"},
    "button.secondary": {"bg": "secondaryContainer", "fg": "onSecondaryContainer"},
    "button.outline": {"border": "outline", "fg": "primary"},
    "button.text": {"fg": "primary"},
    "button.danger": {"bg": "error", "fg": "onError"},
    "input": {
        "bg": "surface",
        "border": "outline",
        "fg": "onSurface",
        "placeholder": "onSurfaceVariant",
        "focusBorder": "primary",
        "errorBorder": "error",
    },
    "card": {"bg": "surfaceContainer", "border": "outlineVariant", "fg": "onSurface"},
    "chip": {
        "bg": "surfaceVariant",
        "fg": "onSurfaceVariant",
        "selectedBg": "secondaryContainer",
        "selectedFg": "onSecondaryContainer",
    },
    "nav": {
        "bg": "surfaceContainer",
        "fg": "onSurfaceVariant",
        "activeFg": "onSecondaryContainer",
        "indicator": "secondaryContainer",
    },
    "snackbar": {
        "bg": "inverseSurface",
        "fg": "inverseOnSurface",
        "action": "inversePrimary",
    },
    "divider": {"line": "outlineVariant"},
    "skeleton": {"bg": "surfaceVariant", "highlight": "surfaceContainerHigh"},
}


def components(pal):
    c = {k: dict(v) for k, v in DEFAULT_COMPONENTS.items()}
    for k, v in pal.d.get("components", {}).items():
        c.setdefault(k, {}).update(v)
    return c


def contrast_pairs(pal, mode):
    """Returns list of (fgName, bgName, kind) kind: text(4.5) | large(3) | ui(3)."""
    C = pal.all_colors(mode)
    P = []

    def add(f, b, kind="text"):
        if f in C and b in C:
            P.append((f, b, kind))

    for base in ("primary", "secondary", "tertiary", "error"):
        add("on" + base[0].upper() + base[1:], base)
        add("on" + base[0].upper() + base[1:] + "Container", base + "Container")
    add("onBackground", "background")
    add("onSurface", "surface")
    add("onSurfaceVariant", "surfaceVariant")
    add("inverseOnSurface", "inverseSurface")
    add("inversePrimary", "inverseSurface")
    for s in (
        "surfaceContainerLowest",
        "surfaceContainerLow",
        "surfaceContainer",
        "surfaceContainerHigh",
        "surfaceContainerHighest",
        "surfaceBright",
        "surfaceDim",
    ):
        add("onSurface", s)
        add("onSurfaceVariant", s)
    for t in ("primary", "secondary", "tertiary", "error"):
        add(t, "background")
        add(t, "surface")
    add("onSurfaceVariant", "surface")
    add("onSurfaceVariant", "background")
    add("outline", "background", "ui")
    add("outline", "surface", "ui")
    for k in pal.ext[mode]:
        add(k, k + "Container")
        add(k, "surface")
    for p in pal.d.get("contrastPairs", []):
        f, b, *rest = p
        kind = rest[0] if rest else "text"
        if f not in C or b not in C:
            die(f"contrastPairs: unknown colour name in {p}")
        P.append((f, b, kind))
    seen = set()
    out = []
    for p in P:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


NEED = {"text": 4.5, "large": 3.0, "ui": 3.0}


def contrast_report(pal):
    rows = []
    for m in MODES:
        C = pal.all_colors(m)
        for f, b, kind in contrast_pairs(pal, m):
            v = contrast(C[f], C[b])
            rows.append((m, f, C[f], b, C[b], kind, v, NEED[kind], v >= NEED[kind]))
    return rows


def kebab(s):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", s).lower()


def pascal(s):
    return s[:1].upper() + s[1:]


def slug_ident(s, default="App"):
    s = re.sub(r"[^A-Za-z0-9]+", " ", s or default).title().replace(" ", "")
    return s or default
