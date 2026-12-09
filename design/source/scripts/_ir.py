"""Tiny retained-mode drawing IR. Screens/boards are built once as a tree of nodes, then painted by the
HTML backend or the FigCraft backend. Coordinates are relative to the parent frame, y grows down."""

import re
from _model import est_w, est_lines

CUR = [None]  # current Theme: text nodes remember it so backends know the font family


def set_theme(t):
    CUR[0] = t


class Node:
    def __init__(self, kind, x, y, w, h, **p):
        self.kind, self.x, self.y, self.w, self.h, self.p, self.kids = (
            kind,
            x,
            y,
            w,
            h,
            p,
            [],
        )

    def add(self, *nodes):
        for n in nodes:
            if n is not None:
                self.kids.append(n)
        return self


def frame(
    x,
    y,
    w,
    h,
    fill=None,
    radius=0,
    stroke=None,
    sw=1,
    shadow=None,
    clip=False,
    opacity=1,
    name="frame",
):
    return Node(
        "frame",
        x,
        y,
        w,
        h,
        fill=fill,
        radius=radius,
        stroke=stroke,
        sw=sw,
        shadow=shadow,
        clip=clip,
        opacity=opacity,
        name=name,
    )


def rect(
    x,
    y,
    w,
    h,
    fill=None,
    radius=0,
    stroke=None,
    sw=1,
    shadow=None,
    opacity=1,
    name="rect",
):
    return Node(
        "rect",
        x,
        y,
        w,
        h,
        fill=fill,
        radius=radius,
        stroke=stroke,
        sw=sw,
        shadow=shadow,
        opacity=opacity,
        name=name,
    )


def ellipse(x, y, w, h, fill=None, stroke=None, sw=1, opacity=1, name="ellipse"):
    return Node(
        "ellipse",
        x,
        y,
        w,
        h,
        fill=fill,
        stroke=stroke,
        sw=sw,
        opacity=opacity,
        name=name,
    )


def text(
    x,
    y,
    s,
    size,
    color,
    font="body",
    weight=400,
    w=None,
    align="left",
    lh=None,
    ls=0,
    lines=1,
    upper=False,
    name=None,
    theme=None,
    opacity=1,
    wrap=None,
    italic=False,
):
    """Text node. If w is given the box is w wide; lines>1 wraps (height reserved = lines*lh), lines==1 truncates with an ellipsis."""
    lh = lh or round(size * 1.35)
    if wrap is None:
        wrap = lines > 1
    autow = w is None
    if autow:
        w = est_w(s, size, font, weight) + 2
    return Node(
        "text",
        x,
        y,
        w,
        lh * (lines if wrap else 1),
        s=s,
        size=size,
        color=color,
        font=font,
        weight=weight,
        align=align,
        lh=lh,
        ls=ls,
        lines=lines,
        wrap=wrap,
        upper=upper,
        name=name or s[:24],
        theme=theme or CUR[0],
        opacity=opacity,
        autow=autow,
        italic=italic,
    )


def icon(x, y, size, name, color, sw=1.7):
    return Node(
        "icon", x, y, size, size, icon=name, color=color, sw=sw, name="ico-" + name
    )


# 24x24 stroke icons: p = SVG paths, c = circles (cx, cy, r). Paths use only M L C Q H V Z, absolute.
ICONS = {
    "requests": dict(
        p=["M6 3 H14 L19 8 V21 H6 Z", "M14 3 V8 H19", "M9.5 13 H15.5", "M9.5 17 H13.5"]
    ),
    "servers": dict(
        p=["M4 4 H20 V10 H4 Z", "M4 14 H20 V20 H4 Z", "M7.5 7 H8", "M7.5 17 H8"]
    ),
    "analytics": dict(p=["M5 20 V11", "M12 20 V4", "M19 20 V8"]),
    "profile": dict(
        c=[(12, 8, 3.8)], p=["M5 20.5 C5 16 8.5 14.2 12 14.2 C15.5 14.2 19 16 19 20.5"]
    ),
    "search": dict(c=[(11, 11, 6.5)], p=["M16 16 L20.5 20.5"]),
    "plus": dict(p=["M12 5 V19", "M5 12 H19"]),
    "filter": dict(p=["M4 7 H20", "M7 12 H17", "M10 17 H14"]),
    "chev-r": dict(p=["M9 5 L16 12 L9 19"]),
    "chev-l": dict(p=["M15 5 L8 12 L15 19"]),
    "chev-d": dict(p=["M5 9 L12 16 L19 9"]),
    "bell": dict(
        p=[
            "M12 3.4 C8.6 3.4 6.4 6.2 6.4 9.6 V13.6 L4 16.6 H20 L17.6 13.6 V9.6 C17.6 6.2 15.4 3.4 12 3.4 Z",
            "M10 18.6 C10 19.8 10.9 20.6 12 20.6 C13.1 20.6 14 19.8 14 18.6",
        ]
    ),
    "more": dict(p=["M5 12 H5.1", "M12 12 H12.1", "M19 12 H19.1"], thick=True),
    "close": dict(p=["M6 6 L18 18", "M18 6 L6 18"]),
    "copy": dict(p=["M9 9 H19 V19 H9 Z", "M5 15 V5 H15"]),
    "check": dict(p=["M5 12.5 L10 17.5 L19 7"]),
    "bolt": dict(p=["M13 3 L5 13.5 H11.5 L10.5 21 L19 10 H12.5 Z"]),
    "archive": dict(p=["M4 5 H20 V9 H4 Z", "M5.5 9 V19 H18.5 V9", "M10 13 H14"]),
    "clock": dict(c=[(12, 12, 8.5)], p=["M12 7.5 V12 L15 14"]),
    "pulse": dict(p=["M3 12 H7 L9.5 6 L14.5 18 L17 12 H21"]),
    "download": dict(p=["M12 4 V15", "M7 10.5 L12 15.5 L17 10.5", "M5 20 H19"]),
    "edit": dict(p=["M5 19 L5.8 15.2 L16 5 L19 8 L8.8 18.2 Z", "M14 7 L17 10"]),
    "trash": dict(p=["M5 7 H19", "M9 7 V4 H15 V7", "M7 7 L8 20 H16 L17 7"]),
    "cpu": dict(
        p=[
            "M7 7 H17 V17 H7 Z",
            "M10 4 V7",
            "M14 4 V7",
            "M10 17 V20",
            "M14 17 V20",
            "M4 10 H7",
            "M4 14 H7",
            "M17 10 H20",
            "M17 14 H20",
        ]
    ),
    "tag": dict(p=["M4 4 H12 L20 12 L12 20 L4 12 Z", "M8 8 H8.1"]),
    "pin": dict(p=["M9 4 H15 L14 10 L17 13 H7 L10 10 Z", "M12 13 V20"]),
    "lock": dict(
        p=[
            "M6 11 H18 V20 H6 Z",
            "M8.5 11 V8 C8.5 5.5 10 4 12 4 C14 4 15.5 5.5 15.5 8 V11",
        ]
    ),
    "back": dict(p=["M15 5 L8 12 L15 19"]),
    "sparkle": dict(
        p=["M12 3 L13.8 9.8 L21 12 L13.8 14.2 L12 21 L10.2 14.2 L3 12 L10.2 9.8 Z"]
    ),
    "minus": dict(p=["M5 12 H19"]),
}

ICONS.setdefault("back", dict(p=["M15 5 L8 12 L15 19"]))
ICONS.setdefault("home", dict(p=["M4 11 L12 4 L20 11 V20 H4 Z", "M10 20 V14 H14 V20"]))
ICONS.setdefault(
    "sparkle",
    dict(p=["M12 3 L13.8 9.8 L21 12 L13.8 14.2 L12 21 L10.2 14.2 L3 12 L10.2 9.8 Z"]),
)
ICONS.setdefault("minus", dict(p=["M5 12 H19"]))
ICONS.setdefault(
    "wifi-off",
    dict(
        p=["M4 4 L20 20", "M5 10 Q12 4 19 10", "M8.5 14 Q12 11.5 15.5 14"],
        c=[(12, 18, 1)],
    ),
)
ICONS.setdefault("alert", dict(p=["M12 4 L21 19 H3 Z", "M12 10 V14", "M12 16.6 V16.7"]))
ICONS.setdefault(
    "inbox",
    dict(
        p=[
            "M4 13 L6.5 5 H17.5 L20 13 V19 H4 Z",
            "M4 13 H9 Q9 16 12 16 Q15 16 15 13 H20",
        ]
    ),
)
