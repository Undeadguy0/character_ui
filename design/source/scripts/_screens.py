"""Screen / component builders on top of _ir. Everything takes a Theme (colours, fonts, radii) and a content dict."""

import math
from _model import *
from _ir import *

W, H = 390, 844


def R(t, k, d):
    return t.r.get(k, d)


def hw(t):
    return heading_weight(t)


def pad(t):
    return {"airy": 24, "regular": 20, "dense": 16}.get(t.density, 20)


def gap(t):
    return {"airy": 14, "regular": 12, "dense": 8}.get(t.density, 12)


# ------------------------------------------------------------------ atoms
def badge(t, label, tone_colors, x, y, h=24, size=12, dot=True):
    fg, bg = tone_colors
    w = est_w(label, size, "body", 600) + (26 + (10 if dot else 0))
    n = frame(x, y, w, h, fill=bg, radius=h / 2, name="badge " + label)
    cx = 11
    if dot:
        n.add(ellipse(11, h / 2 - 3, 6, 6, fill=fg))
        cx = 22
    n.add(
        text(
            cx,
            (h - round(size * 1.3)) / 2,
            label,
            size,
            fg,
            weight=600,
            lh=round(size * 1.3),
            name=label,
        )
    )
    n.w = w
    return n


def button(t, label, x, y, w, h=52, kind="primary", icon_name=None, state="default"):
    """kind: primary|secondary|outline|text|danger; state: default|hover|pressed|focus|disabled|loading"""
    if kind == "primary":
        bg, fg, st = t.primary, t.onPrimary, None
    elif kind == "danger":
        bg, fg, st = t.danger, t.onPrimary if not t.dark else t.bg, None
    elif kind == "secondary":
        bg, fg, st = t.primaryContainer, t.onPrimaryContainer, None
    elif kind == "outline":
        bg, fg, st = None, t.primary, t.outline
    else:
        bg, fg, st = None, t.primary, None
    if state in ("hover", "pressed") and bg:
        bg = mix(bg, fg, 0.10 if state == "hover" else 0.18)
    elif state in ("hover", "pressed"):
        bg = mix(t.bg, t.primary, 0.08 if state == "hover" else 0.16)
    op = 0.38 if state == "disabled" else 1
    n = frame(
        x,
        y,
        w,
        h,
        fill=bg,
        radius=R(t, "md", 14) if h > 40 else R(t, "sm", 10),
        stroke=st,
        sw=1.5,
        opacity=op,
        name=f"button {kind} {state}",
    )
    lab = "···" if state == "loading" else label
    lw = est_w(lab, 15, "body", 600) + (24 if icon_name else 0)
    sx = (w - lw) / 2
    if icon_name and state != "loading":
        n.add(icon(sx, h / 2 - 9, 18, icon_name, fg, 2))
        sx += 24
    n.add(text(sx, (h - 20) / 2, lab, 15, fg, weight=600, lh=20, name=label))
    return n


def button_focus(t, label, x, y, w, h=52, kind="primary", icon_name=None):
    """Button with a visible 2.5 px focus ring (offset 2 px)."""
    r = (R(t, "md", 14) if h > 40 else R(t, "sm", 10)) + 4
    ring = frame(
        x - 4,
        y - 4,
        w + 8,
        h + 8,
        stroke=t.primary,
        sw=2.5,
        radius=r,
        name="focus ring",
    )
    ring.add(button(t, label, 4, 4, w, h, kind, icon_name))
    return ring


def chip(t, label, x, y, selected=False, h=34, icon_name=None):
    w = (
        est_w(label, 13, "body", 600 if selected else 500)
        + 32
        + (22 if icon_name else 0)
    )
    n = frame(
        x,
        y,
        w,
        h,
        fill=t.primary if selected else t.surface,
        radius=h / 2,
        stroke=None if selected else t.line,
        name="chip " + label,
    )
    fg = t.onPrimary if selected else t.text
    cx = 14
    if icon_name:
        n.add(icon(cx, h / 2 - 8, 16, icon_name, fg, 2))
        cx += 22
    n.add(
        text(
            cx,
            (h - 18) / 2,
            label,
            13,
            fg,
            weight=600 if selected else 500,
            lh=18,
            name=label,
        )
    )
    n.w = w
    return n


def field(t, label, value, x, y, w, kind="text", placeholder="", helper=""):
    """label above, 52 px box below. kind: text|focus|error|select|textarea|disabled"""
    h = 96 if kind == "textarea" else 52
    n = frame(x, y, w, 24 + h + (22 if helper else 0), name="field " + label)
    n.add(text(0, 0, label, 13, t.textMuted, weight=600, w=w, lh=18, name="label"))
    stroke, sw, fill = t.outline, 1.2, t.surface
    if kind == "focus":
        stroke, sw = t.primary, 2.2
    if kind == "error":
        stroke, sw = t.danger, 2.2
    op = 0.5 if kind == "disabled" else 1
    box = rect(
        0,
        24,
        w,
        h,
        fill=fill,
        radius=R(t, "md", 14),
        stroke=stroke,
        sw=sw,
        opacity=op,
        name="input",
    )
    n.add(box)
    if value:
        n.add(
            text(
                16,
                24 + (h - 22) / 2 if kind != "textarea" else 24 + 14,
                value,
                16,
                t.text,
                w=w - 56,
                lh=22,
                name="value",
            )
        )
    else:
        n.add(
            text(
                16,
                24 + (h - 22) / 2,
                placeholder,
                16,
                t.textMuted,
                w=w - 56,
                lh=22,
                name="placeholder",
            )
        )
    if kind == "focus":
        n.add(
            rect(
                16 + (est_w(value, 16) + 2 if value else 0),
                24 + 15,
                2,
                22,
                fill=t.primary,
                name="caret",
            )
        )
    if kind == "select":
        n.add(icon(w - 40, 24 + (h - 20) / 2, 20, "chev-d", t.textMuted, 2))
    if kind == "error":
        n.add(icon(w - 40, 24 + (h - 20) / 2, 20, "alert", t.danger, 2))
    if helper:
        n.add(
            text(
                2,
                24 + h + 4,
                helper,
                12,
                t.danger if kind == "error" else t.textMuted,
                w=w,
                lh=16,
                name="helper",
            )
        )
    return n


def toggle(t, x, y, on=True):
    n = frame(
        x,
        y,
        52,
        32,
        fill=t.primary if on else t.track,
        radius=16,
        stroke=None if on else t.outline,
        sw=1.5,
        name="switch " + ("on" if on else "off"),
    )
    n.add(
        ellipse(
            24 if on else 6,
            6 if on else 8,
            22 if on else 18,
            22 if on else 18,
            fill=t.onPrimary if on else t.outline,
        )
    )
    if on:
        n.add(icon(29, 11, 12, "check", t.primary, 3))
    return n


def checkbox(t, x, y, on=True):
    n = frame(
        x,
        y,
        22,
        22,
        fill=t.primary if on else None,
        radius=6,
        stroke=None if on else t.outline,
        sw=1.8,
        name="checkbox",
    )
    if on:
        n.add(icon(3, 3, 16, "check", t.onPrimary, 2.6))
    return n


def status_bar(t, w=W):
    n = frame(0, 0, w, 44, name="status bar")
    n.add(text(26, 12, "9:41", 15, t.text, weight=600, lh=20, w=40, name="time"))
    for i, hh in enumerate((4, 6, 8, 10)):
        n.add(
            rect(w - 84 + i * 5, 28 - hh, 3, hh, fill=t.text, radius=1, name="signal")
        )
    n.add(
        rect(
            w - 52,
            17,
            24,
            12,
            stroke=t.text,
            sw=1,
            radius=3.5,
            opacity=0.8,
            name="battery",
        )
    )
    n.add(rect(w - 50, 19, 16, 8, fill=t.text, radius=2, name="level"))
    n.add(rect(w - 27, 21, 2, 4, fill=t.text, radius=1))
    return n


def nav_bar(t, c, active=0, y=H - 84, w=W):
    n = frame(0, y, w, 84, fill=t.surface, name="bottom nav")
    n.add(rect(0, 0, w, 1, fill=t.line))
    items = c["nav"]
    icons = (c.get("navIcons") or ["requests", "servers", "analytics", "profile"]) + [
        "requests"
    ] * 4
    cw = w / len(items)
    for i, lab in enumerate(items):
        cx = cw * i + cw / 2
        on = i == active
        if on:
            n.add(
                rect(
                    cx - 30,
                    10,
                    60,
                    32,
                    fill=t.primaryContainer,
                    radius=16,
                    name="indicator",
                )
            )
        n.add(
            icon(
                cx - 12,
                14,
                24,
                icons[i],
                t.onPrimaryContainer if on else t.textMuted,
                2 if on else 1.7,
            )
        )
        n.add(
            text(
                cx - cw / 2,
                48,
                lab,
                12,
                t.text if on else t.textMuted,
                weight=600 if on else 500,
                w=cw,
                align="center",
                lh=16,
                name=lab,
            )
        )
    n.add(
        rect(
            w / 2 - 67,
            84 - 12,
            134,
            5,
            fill=t.text,
            radius=3,
            opacity=0.35,
            name="home indicator",
        )
    )
    return n


def app_screen(t, name):
    s = frame(
        0,
        0,
        W,
        H,
        fill=t.bg,
        radius=40,
        clip=True,
        shadow=("#00000038", 14, 36),
        name=name,
    )
    return s


def wash(t, h=300):
    return rect(
        0,
        0,
        W,
        h,
        fill={
            "type": "linearGradient",
            "stops": [t.wash, t.bg],
            "from": [0, 0],
            "to": [0, 1],
        },
        name="wash",
    )


def avatar(t, c, x, y, size=40):
    init = "".join(p[0] for p in c["user"]["name"].split()[:2]).upper()
    n = frame(x, y, size, size, fill=t.primaryContainer, radius=size / 2, name="avatar")
    n.add(
        text(
            0,
            (size - 20) / 2,
            init,
            14,
            t.onPrimaryContainer,
            weight=700,
            w=size,
            align="center",
            lh=20,
            name="initials",
        )
    )
    return n


def item_card(t, c, it, x, y, w, compact=False):
    label, tc = status_colors(t, c, it.get("status"))
    h = 64 if compact else 100
    n = frame(
        x,
        y,
        w,
        h,
        fill=t.surface,
        radius=R(t, "lg", 18),
        stroke=t.line if t.elevation == "flat" or t.dark else None,
        sw=1,
        shadow=t.shadow,
        clip=True,
        name="card " + it["id"],
    )
    n.add(rect(0, 0, 4, h, fill=tc[0], name="status stripe"))
    bw = est_w(label, 12, "body", 600) + 34
    if compact:
        n.add(
            text(
                18,
                12,
                it["title"],
                15,
                t.text,
                weight=600,
                w=w - bw - 40,
                lh=20,
                name="title",
            )
        )
        n.add(
            text(
                18,
                34,
                it["subtitle"],
                13,
                t.textMuted,
                w=w - bw - 40,
                lh=18,
                name="subtitle",
            )
        )
        n.add(badge(t, label, tc, w - bw - 14, (h - 24) / 2))
        return n
    n.add(
        text(
            18,
            14,
            it["title"],
            15,
            t.text,
            weight=600,
            w=w - bw - 44,
            lh=20,
            name="title",
        )
    )
    n.add(badge(t, label, tc, w - bw - 14, 12))
    n.add(
        text(18, 38, it["subtitle"], 13, t.textMuted, w=w - 36, lh=18, name="subtitle")
    )
    n.add(rect(18, 62, w - 36, 1, fill=t.line))
    n.add(text(18, 72, it["id"], 12, t.textMuted, font="mono", lh=16, name="id"))
    if it.get("urgent"):
        ux = 18 + est_w(it["id"], 12, "mono") + 16
        n.add(icon(ux, 72, 15, "bolt", t.danger, 2))
        n.add(
            text(
                ux + 19,
                72,
                c.get("urgentLabel", "Urgent"),
                12,
                t.danger,
                weight=600,
                lh=16,
                name="urgent",
            )
        )
    n.add(
        text(
            w - 18 - 90,
            72,
            it["meta"],
            12,
            t.textMuted,
            font="mono",
            w=90,
            align="right",
            lh=16,
            name="meta",
        )
    )
    return n


def header(t, c, title, sub=None, y=52, right_avatar=True):
    n = frame(0, y, W, 70, name="header")
    n.add(
        text(
            pad(t),
            0,
            title,
            28,
            t.text,
            font="heading",
            weight=hw(t),
            w=W - 2 * pad(t) - 56,
            lh=34,
            ls=-0.4,
            name="title",
        )
    )
    if sub:
        n.add(
            text(
                pad(t),
                38,
                sub,
                13,
                t.textMuted,
                w=W - 2 * pad(t) - 56,
                lh=18,
                name="subtitle",
            )
        )
    if right_avatar:
        n.add(avatar(t, c, W - pad(t) - 40, -1))
    return n


def search_row(t, c, y):
    p = pad(t)
    n = frame(0, y, W, 48, name="search row")
    n.add(
        rect(
            p,
            0,
            W - 2 * p - 58,
            48,
            fill=t.surface,
            radius=R(t, "md", 14),
            stroke=t.outline,
            sw=1.2,
            name="search",
        )
    )
    n.add(icon(p + 14, 14, 20, "search", t.textMuted, 2))
    n.add(
        text(p + 44, 13, c["search"], 15, t.textMuted, w=170, lh=22, name="placeholder")
    )
    n.add(
        frame(
            W - p - 48,
            0,
            48,
            48,
            fill=t.primaryContainer,
            radius=R(t, "md", 14),
            name="filter btn",
        ).add(icon(14, 14, 20, "filter", t.onPrimaryContainer, 2))
    )
    return n


def chips_row(t, c, y):
    n = frame(0, y, W, 34, name="filters")
    x = pad(t)
    for i, f in enumerate(c["filters"]):
        ch = chip(t, f, x, 0, selected=i == 0)
        n.add(ch)
        x += ch.w + 8
    return n


# ------------------------------------------------------------------ screens
def screen_list(t, c, items=None, name="List"):
    s = app_screen(t, name)
    s.add(wash(t), status_bar(t))
    s.add(header(t, c, c["screenTitles"]["list"], f"{len(c['items'])} · {c['app']}"))
    s.add(search_row(t, c, 130), chips_row(t, c, 192))
    y = 242
    p = pad(t)
    ch = 100
    g = gap(t)
    for it in items if items is not None else c["items"]:
        if y + ch > H - 96:
            break
        s.add(item_card(t, c, it, p, y, W - 2 * p))
        y += ch + g
    s.add(nav_bar(t, c, 0))
    return s


def screen_detail(t, c, name="Detail"):
    s = app_screen(t, name)
    s.add(wash(t, 220), status_bar(t))
    p = pad(t)
    d = c["detail"]
    it = c["items"][0]
    s.add(
        icon(p, 58, 24, "back", t.text, 2),
        text(
            p + 36,
            57,
            c["screenTitles"]["detail"],
            18,
            t.text,
            font="heading",
            weight=hw(t),
            w=200,
            lh=26,
            name="topbar title",
        ),
        icon(W - p - 24, 58, 24, "more", t.text, 2),
    )
    label, tc = status_colors(t, c, it["status"])
    b = badge(t, label, tc, p, 108)
    s.add(b)
    tx = p + b.w + 8
    if it.get("urgent"):
        u = badge(
            t, c.get("urgentLabel", "Urgent"), t.tone("danger"), tx, 108, dot=False
        )
        s.add(u)
    nl = est_lines(it["title"], 24, W - 2 * p, "heading", hw(t))
    tl = min(nl, 3)
    s.add(
        text(
            p,
            146,
            it["title"],
            24,
            t.text,
            font="heading",
            weight=hw(t),
            w=W - 2 * p,
            lh=30,
            lines=tl,
            ls=-0.3,
            name="title",
        )
    )
    y = 146 + 30 * tl + 6
    s.add(
        text(
            p,
            y,
            f"{it['id']}  ·  {it['meta']}",
            12,
            t.textMuted,
            font="mono",
            w=W - 2 * p,
            lh=16,
            name="meta",
        )
    )
    y += 34
    rows = d["fields"][:5]
    ch = 12 + 46 * len(rows)
    card = frame(
        p,
        y,
        W - 2 * p,
        ch,
        fill=t.surface,
        radius=R(t, "lg", 18),
        shadow=t.shadow,
        stroke=t.line if t.dark else None,
        name="fields",
    )
    for i, (k, v) in enumerate(rows):
        yy = 6 + i * 46
        card.add(
            text(18, yy + 13, k, 13, t.textMuted, w=120, lh=18, name=k),
            text(
                140,
                yy + 12,
                v,
                15,
                t.text,
                weight=500,
                w=W - 2 * p - 158,
                align="right",
                lh=20,
                name=v,
            ),
        )
        if i < len(rows) - 1:
            card.add(rect(18, yy + 46, W - 2 * p - 36, 1, fill=t.line))
    s.add(card)
    y += ch + 22
    s.add(
        text(
            p,
            y,
            "DESCRIPTION" if c.get("descLabel") is None else c["descLabel"],
            12,
            t.textMuted,
            weight=700,
            ls=0.8,
            w=200,
            lh=16,
            name="overline",
        )
    )
    y += 22
    dl = min(est_lines(d["description"], 15, W - 2 * p), 6)
    s.add(
        text(
            p,
            y,
            d["description"],
            15,
            t.text,
            w=W - 2 * p,
            lh=22,
            lines=dl,
            name="description",
        )
    )
    bar = frame(0, H - 112, W, 112, fill=t.surface, name="action bar")
    bar.add(rect(0, 0, W, 1, fill=t.line))
    a = d["actions"]
    bar.add(
        button(t, a["secondary"], p, 16, 150, 52, "outline"),
        button(t, a["primary"], p + 162, 16, W - 2 * p - 162, 52, "primary", "check"),
    )
    bar.add(rect(W / 2 - 67, 112 - 12, 134, 5, fill=t.text, radius=3, opacity=0.35))
    s.add(bar)
    return s


def screen_dashboard(t, c, name="Dashboard"):
    s = app_screen(t, name)
    s.add(wash(t, 340), status_bar(t))
    p = pad(t)
    s.add(
        text(
            p,
            58,
            f"{c['user']['name'].split()[0]} · {c['user']['role']}",
            14,
            t.textMuted,
            w=250,
            lh=20,
            name="greeting",
        ),
        avatar(t, c, W - p - 40, 52),
    )
    s.add(
        text(
            p,
            82,
            c["screenTitles"]["dashboard"],
            28,
            t.text,
            font="heading",
            weight=hw(t),
            w=300,
            lh=34,
            ls=-0.4,
            name="title",
        )
    )
    hero = frame(
        p,
        134,
        W - 2 * p,
        158,
        fill=t.primary,
        radius=R(t, "xl", 28),
        shadow=t.shadow,
        clip=True,
        name="hero",
    )
    st = c["stats"][0]
    hero.add(
        ellipse(W - 2 * p - 90, -50, 190, 190, fill=t.onPrimary, opacity=0.08),
        ellipse(W - 2 * p - 150, 80, 150, 150, fill=t.onPrimary, opacity=0.06),
    )
    hero.add(
        text(
            22,
            20,
            st["label"].upper(),
            12,
            t.onPrimary,
            weight=700,
            ls=0.8,
            w=200,
            lh=16,
            name="hero label",
            opacity=0.9,
        )
    )
    hero.add(
        text(
            22,
            44,
            st["value"],
            56,
            t.onPrimary,
            font="heading",
            weight=hw(t),
            w=160,
            lh=62,
            ls=-1.5,
            name="hero value",
        )
    )
    for i, v in enumerate((28, 44, 36, 60, 48, 72, 56)):
        hero.add(
            rect(
                W - 2 * p - 22 - (6 - i) * 16,
                138 - v,
                10,
                v,
                fill=t.onPrimary,
                radius=4,
                opacity=0.35 + 0.08 * i,
                name="bar",
            )
        )
    hero.add(
        text(
            22,
            118,
            c["tagline"] or c["app"],
            13,
            t.onPrimary,
            w=190,
            lh=18,
            name="hero sub",
            opacity=0.9,
        )
    )
    s.add(hero)
    tw = (W - 2 * p - 20) / 3
    for i, stt in enumerate(c["stats"][1:4]):
        fg, bg = t.tone(stt.get("tone", "neutral"))
        tile = frame(
            p + i * (tw + 10),
            308,
            tw,
            90,
            fill=t.surface,
            radius=R(t, "lg", 18),
            shadow=t.shadow,
            stroke=t.line if t.dark else None,
            name="tile " + stt["label"],
        )
        tile.add(
            rect(14, 16, 22, 4, fill=fg, radius=2),
            text(
                14,
                28,
                stt["value"],
                26,
                fg,
                font="heading",
                weight=hw(t),
                w=tw - 20,
                lh=32,
                ls=-0.5,
                name="value",
            ),
            text(14, 62, stt["label"], 12, t.textMuted, w=tw - 20, lh=16, name="label"),
        )
        s.add(tile)
    s.add(
        text(
            p,
            420,
            "Recent" if c.get("recentLabel") is None else c["recentLabel"],
            18,
            t.text,
            font="heading",
            weight=hw(t),
            w=200,
            lh=24,
            name="section",
        )
    )
    y = 456
    for it in c["items"][:4]:
        if y + 64 > H - 96:
            break
        s.add(item_card(t, c, it, p, y, W - 2 * p, compact=True))
        y += 64 + 8
    s.add(nav_bar(t, c, 2 if len(c["nav"]) > 2 else 0))
    return s


def screen_form(t, c, name="Form"):
    s = app_screen(t, name)
    s.add(wash(t, 200), status_bar(t))
    p = pad(t)
    f = c["form"]
    s.add(
        icon(p, 58, 24, "close", t.text, 2),
        text(
            p + 36,
            57,
            c["screenTitles"]["form"],
            18,
            t.text,
            font="heading",
            weight=hw(t),
            w=220,
            lh=26,
            name="topbar title",
        ),
    )
    y = 112
    for fd in f["fields"][:5]:
        n = field(
            t,
            fd["label"],
            fd.get("value", ""),
            p,
            y,
            W - 2 * p,
            fd.get("kind", "text"),
            fd.get("placeholder", ""),
            fd.get("helper", ""),
        )
        s.add(n)
        y += n.h + 14
    row = frame(
        p,
        y + 2,
        W - 2 * p,
        56,
        fill=t.surface,
        radius=R(t, "md", 14),
        stroke=t.line,
        name="toggle row",
    )
    row.add(
        text(
            16,
            17,
            f["toggle"],
            15,
            t.text,
            weight=500,
            w=220,
            lh=22,
            name="toggle label",
        ),
        toggle(t, W - 2 * p - 68, 12, True),
    )
    s.add(row)
    bar = frame(0, H - 112, W, 112, fill=t.surface, name="action bar")
    bar.add(rect(0, 0, W, 1, fill=t.line))
    bar.add(
        button(t, f["submit"], p, 16, W - 2 * p, 52, "primary"),
        rect(W / 2 - 67, 100, 134, 5, fill=t.text, radius=3, opacity=0.35),
    )
    s.add(bar)
    return s


def screen_desktop(t, c, name="Desktop"):
    Wd, Hd = 1180, 740
    s = frame(
        0,
        0,
        Wd,
        Hd,
        fill=t.bg,
        radius=14,
        clip=True,
        shadow=("#00000038", 14, 36),
        name=name,
    )
    s.add(rect(0, 0, Wd, 36, fill=t.surface), rect(0, 36, Wd, 1, fill=t.line))
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        s.add(ellipse(16 + i * 20, 12, 12, 12, fill=col))
    s.add(
        text(
            0,
            9,
            c["app"],
            13,
            t.textMuted,
            weight=500,
            w=Wd,
            align="center",
            lh=18,
            name="window title",
        )
    )
    sb = frame(0, 37, 230, Hd - 37, fill=t.surface, name="sidebar")
    sb.add(rect(229, 0, 1, Hd - 37, fill=t.line))
    sb.add(
        text(
            22,
            22,
            c["app"],
            18,
            t.text,
            font="heading",
            weight=hw(t),
            w=190,
            lh=24,
            name="brand",
        )
    )
    icons = (c.get("navIcons") or []) + ["requests"] * 6
    for i, lab in enumerate(c["nav"]):
        on = i == 0
        yy = 72 + i * 46
        if on:
            sb.add(
                rect(12, yy, 206, 40, fill=t.primaryContainer, radius=R(t, "md", 12))
            )
        sb.add(
            icon(
                26,
                yy + 10,
                20,
                icons[i],
                t.onPrimaryContainer if on else t.textMuted,
                2 if on else 1.7,
            ),
            text(
                58,
                yy + 10,
                lab,
                14,
                t.onPrimaryContainer if on else t.text,
                weight=600 if on else 500,
                w=140,
                lh=20,
                name=lab,
            ),
        )
    sb.add(
        avatar(t, c, 18, Hd - 37 - 62, 36),
        text(62, Hd - 37 - 62, c["user"]["name"], 13, t.text, weight=600, w=150, lh=18),
        text(62, Hd - 37 - 44, c["user"]["role"], 12, t.textMuted, w=150, lh=16),
    )
    s.add(sb)
    x0 = 262
    cw = Wd - x0 - 32
    s.add(
        text(
            x0,
            60,
            c["screenTitles"]["list"],
            28,
            t.text,
            font="heading",
            weight=hw(t),
            w=400,
            lh=34,
            ls=-0.4,
            name="title",
        )
    )
    s.add(
        frame(
            x0 + cw - 220,
            58,
            220,
            40,
            fill=t.primary,
            radius=R(t, "md", 12),
            name="primary action",
        ).add(
            icon(18, 10, 20, "plus", t.onPrimary, 2.2),
            text(
                46,
                10,
                c["states"]["emptyAction"],
                14,
                t.onPrimary,
                weight=600,
                w=160,
                lh=20,
                name="label",
            ),
        )
    )
    s.add(
        rect(
            x0 + cw - 220 - 300,
            58,
            288,
            40,
            fill=t.surface,
            radius=R(t, "md", 12),
            stroke=t.outline,
            sw=1.2,
        ),
        icon(x0 + cw - 220 - 286, 68, 20, "search", t.textMuted, 2),
        text(x0 + cw - 220 - 258, 68, c["search"], 14, t.textMuted, w=200, lh=20),
    )
    tw = (cw - 3 * 16) / 4
    for i, stt in enumerate((c["stats"] * 2)[:4]):
        fg, bg = t.tone(stt.get("tone", "neutral"))
        s.add(
            frame(
                x0 + i * (tw + 16),
                120,
                tw,
                88,
                fill=t.surface,
                radius=R(t, "lg", 16),
                shadow=t.shadow,
                stroke=t.line if t.dark else None,
            ).add(
                rect(18, 18, 22, 4, fill=fg, radius=2),
                text(
                    18,
                    30,
                    stt["value"],
                    28,
                    fg,
                    font="heading",
                    weight=hw(t),
                    w=tw - 30,
                    lh=34,
                ),
                text(18, 64, stt["label"], 12, t.textMuted, w=tw - 30, lh=16),
            )
        )
    tb = frame(
        x0,
        228,
        cw,
        56 + 56 * 6,
        fill=t.surface,
        radius=R(t, "lg", 16),
        shadow=t.shadow,
        stroke=t.line if t.dark else None,
        clip=True,
        name="table",
    )
    cols = [
        (24, "ID", 90),
        (120, "Title", 330),
        (470, "Owner", 200),
        (700, "Status", 150),
        (cw - 24 - 100, "Updated", 100),
    ]
    tb.add(rect(0, 0, cw, 44, fill=t.track))
    for x, lab, w in cols:
        tb.add(
            text(
                x,
                13,
                lab.upper(),
                11,
                t.textMuted,
                weight=700,
                ls=0.8,
                w=w,
                lh=16,
                name=lab,
                align="right" if lab == "Updated" else "left",
            )
        )
    its = (c["items"] * 3)[:6]
    for i, it in enumerate(its):
        yy = 44 + i * 56
        label, tc = status_colors(t, c, it.get("status"))
        tb.add(rect(0, yy, cw, 1, fill=t.line))
        tb.add(
            text(24, yy + 19, it["id"], 12, t.textMuted, font="mono", w=90, lh=16),
            text(120, yy + 17, it["title"], 14, t.text, weight=600, w=330, lh=20),
            text(
                470,
                yy + 17,
                it["subtitle"].split(",")[0],
                14,
                t.textMuted,
                w=200,
                lh=20,
            ),
            badge(t, label, tc, 700, yy + 16),
            text(
                cw - 124,
                yy + 19,
                it["meta"],
                12,
                t.textMuted,
                font="mono",
                w=100,
                align="right",
                lh=16,
            ),
        )
    s.add(tb)
    s.w, s.h = Wd, Hd
    return s


# ------------------------------------------------------------------ state screens (handoff previews)
def _chrome(t, c, name, title=None):
    s = app_screen(t, name)
    s.add(wash(t), status_bar(t))
    s.add(header(t, c, title or c["screenTitles"]["list"], c["app"]))
    s.add(search_row(t, c, 130), chips_row(t, c, 192))
    return s


def state_loading(t, c, name="Loading (skeleton)"):
    s = _chrome(t, c, name)
    p = pad(t)
    y = 242
    for i in range(4):
        card = frame(
            p,
            y,
            W - 2 * p,
            100,
            fill=t.surface,
            radius=R(t, "lg", 18),
            shadow=t.shadow,
            stroke=t.line if t.dark else None,
            name="skeleton card",
        )
        for x, yy, w, h, r in (
            (18, 16, 190, 16, 6),
            (W - 2 * p - 100, 14, 82, 22, 11),
            (18, 42, 250, 12, 6),
            (18, 72, 70, 12, 6),
            (W - 2 * p - 100, 72, 82, 12, 6),
        ):
            card.add(rect(x, yy, w, h, fill=t.track, radius=r, name="bone"))
        s.add(card)
        y += 100 + gap(t)
    s.add(nav_bar(t, c, 0))
    return s


def state_empty(t, c, name="Empty"):
    s = _chrome(t, c, name)
    st = c["states"]
    cx = W / 2
    s.add(
        ellipse(cx - 70, 300, 140, 140, fill=t.primaryContainer),
        icon(cx - 32, 338, 64, "inbox", t.onPrimaryContainer, 1.6),
    )
    s.add(
        text(
            40,
            470,
            st["emptyTitle"],
            22,
            t.text,
            font="heading",
            weight=hw(t),
            w=W - 80,
            align="center",
            lh=28,
            name="title",
        )
    )
    s.add(
        text(
            48,
            506,
            st["emptyBody"],
            15,
            t.textMuted,
            w=W - 96,
            align="center",
            lh=22,
            lines=3,
            name="body",
        )
    )
    s.add(button(t, st["emptyAction"], cx - 100, 584, 200, 52, "primary", "plus"))
    s.add(nav_bar(t, c, 0))
    return s


def state_error(t, c, name="Error"):
    s = _chrome(t, c, name)
    st = c["states"]
    cx = W / 2
    fg, bg = t.tone("danger")
    s.add(
        ellipse(cx - 70, 300, 140, 140, fill=bg),
        icon(cx - 32, 338, 64, "alert", fg, 1.6),
    )
    s.add(
        text(
            40,
            470,
            st["errorTitle"],
            22,
            t.text,
            font="heading",
            weight=hw(t),
            w=W - 80,
            align="center",
            lh=28,
            name="title",
        )
    )
    s.add(
        text(
            48,
            506,
            st["errorBody"],
            15,
            t.textMuted,
            w=W - 96,
            align="center",
            lh=22,
            lines=3,
            name="body",
        )
    )
    s.add(button(t, st["retry"], cx - 100, 584, 200, 52, "outline"))
    s.add(nav_bar(t, c, 0))
    return s


def state_offline(t, c, name="Offline (cached)"):
    s = app_screen(t, name)
    s.add(wash(t), status_bar(t))
    st = c["states"]
    p = pad(t)
    s.add(header(t, c, c["screenTitles"]["list"], c["app"], y=100))
    fg, bg = t.tone("warning")
    ban = frame(0, 44, W, 44, fill=bg, name="offline banner")
    ban.add(
        icon(p, 12, 20, "wifi-off", fg, 2),
        text(
            p + 30,
            12,
            st["offlineTitle"],
            14,
            fg,
            weight=600,
            w=W - 2 * p - 30,
            lh=20,
            name="banner",
        ),
    )
    s.add(ban)
    s.add(
        text(
            p,
            176,
            st["offlineBody"],
            13,
            t.textMuted,
            w=W - 2 * p,
            lh=18,
            lines=2,
            name="hint",
        )
    )
    y = 226
    for it in c["items"]:
        if y + 100 > H - 96:
            break
        s.add(item_card(t, c, it, p, y, W - 2 * p))
        y += 100 + gap(t)
    s.add(nav_bar(t, c, 0))
    return s


def state_longtext(t, c, name="Long text & big numbers"):
    s = _chrome(t, c, name)
    p = pad(t)
    long_it = dict(c["items"][0])
    long_it["title"] = c["longText"]
    long_it["subtitle"] = c["longText"]
    big = dict(c["items"][1])
    big["id"] = "#1 000 000"
    big["meta"] = "10 000 items"
    big["title"] = "Short"
    y = 242
    for it in (long_it, big, dict(c["items"][2], title=c["longText"][:40] + "…")):
        s.add(item_card(t, c, it, p, y, W - 2 * p))
        y += 100 + gap(t)
    s.add(
        text(
            p,
            y + 6,
            "0 · 10 000+",
            22,
            t.text,
            font="mono",
            weight=500,
            w=W - 2 * p,
            lh=28,
            name="numbers",
        )
    )
    s.add(nav_bar(t, c, 0))
    return s


SCREENS = {
    "list": screen_list,
    "detail": screen_detail,
    "dashboard": screen_dashboard,
    "form": screen_form,
    "desktop": screen_desktop,
}
STATE_SCREENS = [
    state_loading,
    state_empty,
    state_error,
    state_offline,
    state_longtext,
    screen_list,
]
