"""Theme + content model shared by the HTML and FigCraft backends (python3 stdlib only)."""

import math
from pathlib import Path
from _lib import *

TONES = ("success", "warning", "danger", "info", "accent", "neutral")

DEFAULT_CONTENT = {
    "app": "My App",
    "tagline": "",
    "entity": "Item",
    "entityPlural": "Items",
    "user": {"name": "Alex Morgan", "role": "Admin"},
    "screenTitles": {
        "list": "Items",
        "detail": "Item #1042",
        "dashboard": "Overview",
        "form": "New item",
    },
    "stats": [
        {"label": "Open", "value": "12", "tone": "info"},
        {"label": "Urgent", "value": "3", "tone": "danger"},
        {"label": "Done", "value": "48", "tone": "success"},
    ],
    "statuses": {
        "new": {"label": "New", "tone": "accent"},
        "progress": {"label": "In progress", "tone": "info"},
        "done": {"label": "Done", "tone": "success"},
        "rejected": {"label": "Rejected", "tone": "danger"},
    },
    "items": [
        {
            "id": "#1042",
            "title": "Create a new project workspace",
            "subtitle": "Alex Morgan, Platform team",
            "meta": "2 h ago",
            "status": "new",
            "urgent": True,
        },
        {
            "id": "#1041",
            "title": "Extend storage quota",
            "subtitle": "Sam Lee, Data team",
            "meta": "5 h ago",
            "status": "progress",
        },
        {
            "id": "#1040",
            "title": "Rotate API credentials",
            "subtitle": "Dana Cruz, Security",
            "meta": "Yesterday",
            "status": "done",
        },
        {
            "id": "#1039",
            "title": "Add a seat to the design plan",
            "subtitle": "Mia Novak, Design",
            "meta": "Mon",
            "status": "rejected",
        },
    ],
    "detail": {
        "fields": [
            ["Owner", "Alex Morgan"],
            ["Team", "Platform"],
            ["Created", "Dec 7, 09:41"],
            ["Priority", "Urgent"],
        ],
        "description": "Please create a workspace for the new project with the standard roles and a shared storage folder. Access is needed by the end of the week.",
        "actions": {"primary": "Approve", "secondary": "Reject"},
    },
    "form": {
        "fields": [
            {"label": "Title", "value": "Extend storage quota", "kind": "text"},
            {"label": "Team", "value": "Data team", "kind": "select"},
            {
                "label": "Amount (GB)",
                "value": "",
                "placeholder": "e.g. 500",
                "kind": "focus",
            },
            {
                "label": "Contact email",
                "value": "sam@",
                "kind": "error",
                "helper": "Enter a full email address",
            },
        ],
        "toggle": "Mark as urgent",
        "submit": "Create",
    },
    "nav": ["Items", "Servers", "Analytics", "Profile"],
    "navIcons": ["requests", "servers", "analytics", "profile"],
    "filters": ["All", "New", "In progress", "Done"],
    "search": "Search",
    "states": {
        "emptyTitle": "Nothing here yet",
        "emptyBody": "Items you create will show up in this list.",
        "emptyAction": "Create item",
        "errorTitle": "Could not load",
        "errorBody": "Check your connection and try again.",
        "retry": "Try again",
        "offlineTitle": "You are offline",
        "offlineBody": "Showing saved data. Changes will sync when you reconnect.",
    },
    "longText": "An unusually long title that does not fit on one line and has to wrap or truncate gracefully without breaking the layout of the card",
}


def load_content(path=None):
    c = json.loads(json.dumps(DEFAULT_CONTENT))
    if path:
        u = load_json(path)
        for k, v in u.items():
            if (
                isinstance(v, dict)
                and isinstance(c.get(k), dict)
                and k not in ("statuses",)
            ):
                c[k].update(v)
            else:
                c[k] = v
    return c


# --------------------------------------------------------------------------- theme
CONCEPT_REQUIRED = [
    "bg",
    "surface",
    "text",
    "textMuted",
    "primary",
    "onPrimary",
    "accent",
    "success",
    "warning",
    "danger",
    "info",
    "outline",
    "line",
]


class Theme:
    """Flat colour set a screen renderer needs, for one mode."""

    def __init__(
        self,
        mode,
        c,
        fonts,
        radius,
        density="regular",
        elevation="soft",
        tone_map=None,
        name="",
    ):
        (
            self.mode,
            self.c,
            self.fonts,
            self.r,
            self.density,
            self.elevation,
            self.name,
        ) = mode, c, fonts, radius, density, elevation, name
        self._tone = tone_map or {}
        self.dark = mode == "dark"

    def __getattr__(self, k):
        try:
            return self.c[k]
        except KeyError:
            raise AttributeError(k)

    def tone(self, t):
        """(fg, container) for a tone name; fg passes 4.5:1 on its container."""
        if t in self._tone:
            return self._tone[t]
        return self._tone["neutral"]

    @property
    def shadow(self):
        if self.elevation == "flat":
            return None
        return (
            ("#00000066" if self.dark else "#1B2B3012", 6, 18)
            if self.elevation == "soft"
            else ("#00000040" if self.dark else "#1B2B3022", 2, 6)
        )


def _tones_from(c, container_of):
    tm = {}
    for t in ("success", "warning", "danger", "info", "accent"):
        bg = container_of(t)
        tm[t] = (adjust_to_contrast(c[t], bg, 4.5), bg)
    nb = mix(
        c["muted"] if "muted" in c else c["textMuted"],
        c["bg"],
        0.86 if not c.get("_dark") else 0.8,
    )
    tm["neutral"] = (
        adjust_to_contrast(c.get("textMuted", c.get("muted")), nb, 4.5),
        nb,
    )
    return tm


def themes_from_concept(concept):
    pal = concept["palette"]
    out = {}
    for mode in MODES:
        p = pal.get(mode)
        if p is None:
            p = pal["light"] if mode == "light" else None
        if p is None:
            continue
        miss = [k for k in CONCEPT_REQUIRED if k not in p]
        if miss:
            die(f"concept {concept.get('name')}: palette.{mode} missing {miss}")
        c = {
            k: v.upper() if isinstance(v, str) and v.startswith("#") else v
            for k, v in p.items()
        }
        dark = mode == "dark"
        c["muted"] = c["textMuted"]
        c["_dark"] = dark
        c["primaryContainer"] = p.get("primaryContainer") or mix(
            c["primary"], c["bg"], 0.80 if dark else 0.88
        )
        c["onPrimaryContainer"] = adjust_to_contrast(
            c["primary"], c["primaryContainer"], 4.5
        )
        c["track"] = mix(c["text"], c["bg"], 0.90 if dark else 0.93)
        c["wash"] = p.get("wash") or mix(c["primary"], c["bg"], 0.85 if dark else 0.90)
        c["card"] = c["surface"]
        k = 0.78 if dark else 0.87
        tm = _tones_from(c, lambda t: mix(c[t], c["bg"], k))
        out[mode] = Theme(
            mode,
            c,
            concept.get("fonts", {}),
            concept.get("shape", {}).get("radius", {}),
            concept.get("shape", {}).get("density", "regular"),
            concept.get("shape", {}).get("elevation", "soft"),
            tm,
            concept.get("name", ""),
        )
    return out


def themes_from_palette(pal, content):
    out = {}
    F = pal.fonts()
    H_ = F.get("heading", F["sans"])
    fonts = {
        "heading": {
            "family": H_["family"],
            "fallback": H_.get("fallback", ""),
            "weight": int(H_.get("weight", 600)),
        },
        "body": {
            "family": F["sans"]["family"],
            "fallback": F["sans"].get("fallback", ""),
        },
        "mono": {
            "family": F.get("mono", F["sans"])["family"],
            "fallback": F.get("mono", F["sans"]).get("fallback", ""),
        },
    }
    R = pal.radius()
    radius = {
        "sm": R.get("sm", 8),
        "md": R.get("md", 12),
        "lg": R.get("lg", 16),
        "xl": R.get("xl", 28),
    }
    for mode in MODES:
        S = pal.sem[mode]
        X = pal.extra[mode]
        E = pal.ext[mode]
        dark = mode == "dark"
        c = {
            "bg": S["background"],
            "surface": X.get(
                "card",
                S["surfaceContainer"]
                if S["surfaceContainer"] != S["background"]
                else S["surface"],
            ),
            "text": S["onSurface"],
            "textMuted": S["onSurfaceVariant"],
            "muted": S["onSurfaceVariant"],
            "primary": S["primary"],
            "onPrimary": S["onPrimary"],
            "accent": S["tertiary"],
            "danger": S["error"],
            "outline": S["outline"],
            "line": S["outlineVariant"],
            "primaryContainer": S["primaryContainer"],
            "onPrimaryContainer": S["onPrimaryContainer"],
            "track": S["surfaceVariant"],
            "wash": X.get("haloStart")
            or mix(S["primary"], S["background"], 0.85 if dark else 0.9),
        }
        for t in ("success", "warning", "info"):
            c[t] = (
                E[t][0]
                if t in E
                else mix(S["primary"], S["onSurface"], 0.0)
                if t == "info"
                else S["primary"]
            )
        tm = {}

        def ext(*names):
            for n in names:
                if n in E:
                    return E[n]

        for t, names in {
            "success": ("success", "statusDone", "ok"),
            "warning": ("warning", "statusWarning"),
            "danger": ("danger", "statusRejected", "urgent"),
            "info": ("info", "statusInProgress"),
            "accent": ("statusNew", "accent"),
        }.items():
            e = ext(*names)
            if e:
                tm[t] = (e[0], e[1])
        tm.setdefault("danger", (S["error"], S["errorContainer"]))
        tm.setdefault("accent", (S["tertiary"], S["tertiaryContainer"]))
        tm.setdefault("info", (S["primary"], S["primaryContainer"]))
        for t in ("success", "warning"):
            col = {
                "success": "#2E7D5B" if not dark else "#7FDDB0",
                "warning": "#8A5A00" if not dark else "#F2C46B",
            }[t]
            bg = mix(col, S["background"], 0.78 if dark else 0.87)
            tm.setdefault(t, (adjust_to_contrast(col, bg, 4.5), bg))
        ne = ext("neutral", "statusCancelled")
        tm["neutral"] = (
            (ne[0], ne[1]) if ne else (S["onSurfaceVariant"], S["surfaceVariant"])
        )
        for t in ("success", "warning", "info"):
            c[t] = tm[t][0]
        out[mode] = Theme(
            mode,
            c,
            fonts,
            radius,
            pal.d.get("preview", {}).get("density", "regular"),
            pal.d.get("preview", {}).get("elevation", "soft"),
            tm,
            pal.meta.get("name", ""),
        )
    return out


# per-status override from palette extended keys: content.statuses[k].ext (e.g. "statusNew")
def status_colors(t, content, key, pal_ext=None):
    st = content["statuses"].get(key, {"label": key, "tone": "neutral"})
    return st.get("label", key), t.tone(st.get("tone", "neutral"))


# --------------------------------------------------------------------------- text metrics
def est_w(s, size, font="body", weight=400):
    k = {"body": 0.54, "heading": 0.56, "mono": 0.61}.get(font, 0.56)
    if weight >= 600:
        k += 0.03
    return len(s) * size * k


def est_lines(s, size, width, font="body", weight=400):
    words = s.split()
    lines = 1
    cur = 0.0
    sp = est_w(" ", size, font, weight)
    for w in words:
        ww = est_w(w, size, font, weight)
        if cur and cur + sp + ww > width:
            lines += 1
            cur = ww
        else:
            cur = cur + (sp if cur else 0) + ww
    return lines


def font_css(t, role):
    f = t.fonts.get(role) or t.fonts.get("body") or {"family": "Inter"}
    fam = f"'{f['family']}'" + (
        ", " + f["fallback"]
        if f.get("fallback")
        else (
            ", ui-monospace, monospace" if role == "mono" else ", system-ui, sans-serif"
        )
    )
    return fam


def font_family(t, role):
    f = t.fonts.get(role) or t.fonts.get("body") or {"family": "Inter"}
    return f["family"]


def heading_weight(t):
    return int((t.fonts.get("heading") or {}).get("weight", 600))
