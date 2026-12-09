"""Sheets (big boards) assembled from the IR: concept boards, component sheet, state sheet."""

from _model import *
from _ir import *
from _screens import *

SW_ROLES = [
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
]
PHONE_W = 390


def panel(t, x, y, w, h, title=None, fill=None):
    n = frame(
        x,
        y,
        w,
        h,
        fill=fill or t.bg,
        radius=24,
        stroke=t.line,
        sw=1.2,
        name="panel " + (title or ""),
    )
    if title:
        n.add(
            text(
                28,
                22,
                title.upper(),
                12,
                t.textMuted,
                weight=700,
                ls=1.0,
                w=w - 56,
                lh=16,
                name=title,
            )
        )
    return n


def swatch(t, label, hexv, x, y, w=84):
    n = frame(x, y, w, 96, name="swatch " + label)
    n.add(rect(0, 0, w - 8, 52, fill=hexv, radius=12, stroke=t.line, sw=1))
    n.add(
        text(0, 58, label, 10, t.text, weight=600, w=w - 4, lh=13, name=label),
        text(0, 73, hexv, 10, t.textMuted, font="mono", w=w - 4, lh=13, name=hexv),
    )
    return n


def swatch_grid(t, items, x, y, w, sw_w=84):
    n = frame(x, y, w, 10, name="swatches")
    per = max(1, int(w // (sw_w + 8)))
    rows = 0
    for i, (lab, hx) in enumerate(items):
        n.add(swatch(t, lab, hx, (i % per) * (sw_w + 8), (i // per) * 108, sw_w))
        rows = i // per + 1
    n.h = rows * 108
    return n


def chipbar(t, labels, x, y, selected=0):
    n = frame(x, y, 10, 34)
    cx = 0
    for i, l in enumerate(labels):
        c = chip(t, l, cx, 0, selected=i == selected)
        n.add(c)
        cx += c.w + 8
    n.w = cx
    return n


# ----------------------------------------------------------------- concept board
def concept_board(concept, content, themes):
    tl, td = themes["light"], themes.get("dark")
    set_theme(tl)
    screens = concept.get("screens") or ["list", "detail", "dashboard"]
    modes = [m for m in ("light", "dark") if m in themes]
    # strip geometry
    sx = 0
    places = []
    for sc in screens:
        for m in modes:
            w = 1180 if sc == "desktop" else PHONE_W
            places.append((sc, m, sx, w))
            sx += w + 36
    strip_w = sx - 36
    Wrow = max(strip_w, 2200)
    row = frame(0, 0, Wrow, 10, name="concept " + concept.get("name", ""))
    y = 0
    # title band
    row.add(
        text(
            0,
            y,
            concept.get("name", "Concept"),
            44,
            tl.text,
            font="heading",
            weight=hw(tl),
            w=900,
            lh=52,
            ls=-0.8,
            name="concept name",
        )
    )
    row.add(
        text(
            0,
            y + 56,
            concept.get("mood", ""),
            17,
            tl.textMuted,
            w=1300,
            lh=24,
            name="mood",
        )
    )
    row.add(
        text(
            0,
            y + 88,
            concept.get("pitch", ""),
            15,
            tl.text,
            w=1300,
            lh=22,
            lines=2,
            name="pitch",
        )
    )
    cx = 0
    for tr in concept.get("traits", [])[:6]:
        c = chip(tl, tr, cx, y + 140, selected=False)
        row.add(c)
        cx += c.w + 8
    y += 200
    # palette band
    pw = (Wrow - 24) / 2 if len(modes) == 2 else Wrow
    for i, m in enumerate(modes):
        t = themes[m]
        p = panel(t, i * (pw + 24), y, pw, 200, f"Palette · {m}")
        p.add(
            swatch_grid(
                t,
                [(k, t.c[k]) for k in SW_ROLES if k in t.c],
                28,
                52,
                pw - 56,
                sw_w=int((pw - 56) / 12 - 8),
            )
        )
        row.add(p)
    y += 224
    # phones
    for sc, m, x, w in places:
        t = themes[m]
        node = SCREENS[sc](t, content, name=f"{sc} · {m}")
        node.x, node.y = x, y + 30
        row.add(
            text(
                x,
                y,
                f"{sc} · {m}",
                13,
                tl.textMuted,
                weight=600,
                w=300,
                lh=18,
                name="label",
            ),
            node,
        )
        ph = node.h if sc != "desktop" else 740
    y += 30 + 844 + 40
    # specimen + components
    th = tl
    spec = panel(tl, 0, y, 760, 640, "Типографика")
    hf = font_family(tl, "heading")
    bf = font_family(tl, "body")
    mf = font_family(tl, "mono")
    spec.add(
        text(
            28,
            56,
            "Aa",
            96,
            tl.primary,
            font="heading",
            weight=hw(tl),
            w=200,
            lh=104,
            ls=-2,
            name="Aa",
        )
    )
    spec.add(
        text(
            250,
            66,
            hf,
            22,
            tl.text,
            font="heading",
            weight=hw(tl),
            w=450,
            lh=28,
            name="heading family",
        ),
        text(250, 98, "Headings · " + str(hw(tl)), 13, tl.textMuted, w=450, lh=18),
        text(250, 128, bf + " · body", 15, tl.text, w=450, lh=22),
        text(
            250, 154, mf + " · codes, numbers", 13, tl.text, font="mono", w=450, lh=18
        ),
    )
    y2 = 190
    for s, role, w, label, lh_ in (
        (32, "heading", hw(tl), content["app"], 40),
        (22, "heading", hw(tl), content["screenTitles"]["list"], 28),
        (16, "body", 400, "The quick brown fox jumps over the lazy dog 0123456789", 24),
        (14, "body", 400, "Быстрая коричневая лиса прыгает через ленивую собаку", 20),
        (13, "mono", 400, "#1042  192.168.0.14  12 000 · 99.9%", 18),
    ):
        spec.add(
            text(
                28,
                y2,
                label,
                s,
                tl.text,
                font=role,
                weight=w,
                w=704,
                lh=lh_,
                name=label[:20],
            )
        )
        y2 += lh_ + 14
    r = tl.r
    for i, (k, d) in enumerate((("sm", 10), ("md", 16), ("lg", 18), ("xl", 28))):
        spec.add(
            rect(
                28 + i * 90,
                y2 + 10,
                72,
                56,
                fill=tl.primaryContainer,
                radius=r.get(k, d),
                stroke=tl.primary,
                sw=1.2,
            ),
            text(
                28 + i * 90,
                y2 + 72,
                f"{k} · {r.get(k, d)}",
                12,
                tl.textMuted,
                w=72,
                align="center",
                lh=16,
            ),
        )
    row.add(spec)
    cx = 784
    cw = (Wrow - cx - 24) / (len(modes))
    for m in modes:
        t = themes[m]
        pnl = panel(t, cx, y, cw, 640, f"Components · {m}")
        yy = 56
        pnl.add(
            button(t, "Primary", 28, yy, 170, 48, "primary"),
            button(t, "Secondary", 210, yy, 170, 48, "secondary"),
            button(t, "Outline", 392, yy, 150, 48, "outline"),
            button(t, "Delete", 554, yy, 130, 48, "danger"),
        )
        yy += 72
        pnl.add(
            field(t, "Label", "Value", 28, yy, 300, "text"),
            field(t, "Focused", "", 348, yy, 300, "focus", placeholder="Type…"),
        )
        yy += 84
        pnl.add(
            field(t, "Error", "sam@", 28, yy, 300, "error", helper="Helper text"),
            toggle(t, 348, yy + 36, True),
            toggle(t, 420, yy + 36, False),
            checkbox(t, 500, yy + 41, True),
            checkbox(t, 540, yy + 41, False),
        )
        yy += 112
        pnl.add(chipbar(t, content["filters"], 28, yy))
        yy += 50
        bx = 28
        for k, st in list(content["statuses"].items())[:5]:
            lab, tc = status_colors(t, content, k)
            b = badge(t, lab, tc, bx, yy)
            pnl.add(b)
            bx += b.w + 8
        yy += 42
        icw = min(cw - 56, 400)
        pnl.add(item_card(t, content, content["items"][0], 28, yy, icw))
        sn = frame(
            28, yy + 116, icw, 52, fill=t.text, radius=R(t, "sm", 10), name="snackbar"
        )
        sn.add(
            text(16, 15, "Saved", 14, t.bg, lh=20),
            text(
                icw - 80, 15, "Undo", 14, t.wash, weight=700, w=64, align="right", lh=20
            ),
        )
        pnl.add(sn)
        cx += cw + 24
        row.add(pnl)
    y += 640
    row.h = y
    row.w = Wrow
    return row


def concepts_sheet(spec, content, themes_by_concept):
    n = frame(0, 0, 10, 10, fill=None, name="concepts sheet")
    y = 0
    W_ = 0
    set_theme(next(iter(themes_by_concept.values()))["light"])
    n.add(
        text(
            0,
            y,
            f"{content['app']} · visual directions",
            64,
            "#111111",
            font="heading",
            weight=700,
            w=1600,
            lh=72,
            ls=-1.2,
            name="sheet title",
        )
    )
    y += 120
    heads = []
    for c in spec["concepts"]:
        th = themes_by_concept[c["id"] if "id" in c else c["name"]]
        b = concept_board(c, content, th)
        b.y = y
        n.add(b)
        y += b.h + 140
        W_ = max(W_, b.w)
    n.w, n.h = W_, y
    return n


# ----------------------------------------------------------------- components sheet (handoff)
def components_sheet(pal, content, themes):
    set_theme(themes["light"])
    modes = [m for m in MODES if m in themes]
    PW = 1180
    n = frame(0, 0, 10, 10, name="components sheet")
    gapx = 40
    for mi, m in enumerate(modes):
        t = themes[m]
        X = mi * (PW + gapx)
        p = panel(
            t,
            X,
            0,
            PW,
            10,
            f"{pal.meta.get('name', '')} · компоненты · {'светлая' if m == 'light' else 'тёмная'}",
        )
        y = 60
        # colours
        p.add(
            text(
                28,
                y,
                "Цветовые роли",
                20,
                t.text,
                font="heading",
                weight=hw(t),
                w=400,
                lh=26,
            )
        )
        y += 38
        C = pal.all_colors(m)
        items = list(C.items())
        g = swatch_grid(t, items, 28, y, PW - 56, sw_w=132)
        p.add(g)
        y += g.h + 24
        # type
        p.add(
            text(
                28,
                y,
                "Типографика",
                20,
                t.text,
                font="heading",
                weight=hw(t),
                w=400,
                lh=26,
            )
        )
        y += 38
        F = pal.fonts()
        for role, (s, lh_, w, ls, fam) in pal.type_scale().items():
            if role.startswith("display"):
                continue
            p.add(
                text(28, y + 4, role, 12, t.textMuted, font="mono", w=140, lh=16),
                text(
                    180,
                    y,
                    "Быстрая лиса 0123 · The quick fox",
                    s,
                    t.text,
                    font="mono"
                    if fam == "mono"
                    else (
                        "heading" if role.startswith(("headline", "title")) else "body"
                    ),
                    weight=w,
                    w=PW - 400,
                    lh=lh_,
                    ls=ls,
                    name=role,
                ),
                text(
                    PW - 190,
                    y + 4,
                    f"{s}/{lh_} · {w}",
                    12,
                    t.textMuted,
                    font="mono",
                    w=160,
                    align="right",
                    lh=16,
                ),
            )
            y += max(lh_, 20) + 12
        y += 16
        p.add(
            text(
                28,
                y,
                "Кнопки: варианты × состояния",
                20,
                t.text,
                font="heading",
                weight=hw(t),
                w=500,
                lh=26,
            )
        )
        y += 40
        states = ["default", "hover", "pressed", "focus", "disabled", "loading"]
        state_labels = {
            "default": "покой",
            "hover": "наведение",
            "pressed": "нажатие",
            "focus": "фокус",
            "disabled": "недоступно",
            "loading": "загрузка",
        }
        for i, stt in enumerate(states):
            p.add(
                text(
                    160 + i * 168,
                    y,
                    state_labels[stt],
                    12,
                    t.textMuted,
                    font="mono",
                    w=150,
                    lh=16,
                )
            )
        y += 24
        for kind in ("primary", "secondary", "outline", "text", "danger"):
            p.add(text(28, y + 15, kind, 13, t.text, weight=600, w=120, lh=18))
            for i, stt in enumerate(states):
                btn_label = {
                    "primary": "Обсудить",
                    "secondary": "Отмена",
                    "outline": "Оригинал",
                    "text": "Подробнее",
                    "danger": "Удалить",
                }[kind]
                b = (
                    button_focus(t, btn_label, 160 + i * 168, y, 140, 48, kind)
                    if stt == "focus"
                    else button(
                        t, btn_label, 160 + i * 168, y, 140, 48, kind, state=stt
                    )
                )
                p.add(b)
            y += 68
        y += 12
        p.add(
            text(
                28,
                y,
                "Поля, выбор, чипы, статусы",
                20,
                t.text,
                font="heading",
                weight=hw(t),
                w=500,
                lh=26,
            )
        )
        y += 40
        for i, (kd, val, hp) in enumerate(
            (
                ("text", "Значение", ""),
                ("focus", "", ""),
                ("error", "bad@", "Введите адрес полностью"),
                ("disabled", "Заблокировано", ""),
            )
        ):
            p.add(
                field(
                    t,
                    kd,
                    val,
                    28 + i * 280,
                    y,
                    256,
                    kd,
                    placeholder="Введите…",
                    helper=hp,
                )
            )
        y += 120
        p.add(
            toggle(t, 28, y, True),
            toggle(t, 96, y, False),
            checkbox(t, 180, y + 5, True),
            checkbox(t, 218, y + 5, False),
        )
        y += 56
        p.add(chipbar(t, content["filters"], 28, y))
        y += 52
        bx = 28
        for k in list(content["statuses"])[:4]:
            lab, tc = status_colors(t, content, k)
            b = badge(t, lab, tc, bx, y)
            p.add(b)
            bx += b.w + 8
        y += 44
        p.add(
            item_card(t, content, content["items"][0], 28, y, 380),
            item_card(t, content, content["items"][1], 424, y, 380, compact=True),
        )
        sn = frame(
            424,
            y + 80,
            380,
            52,
            fill=t.c.get("text"),
            radius=R(t, "sm", 10),
            name="snackbar",
        ).add(
            text(16, 15, "Сохранено", 14, t.bg, lh=20),
            text(
                280, 15, "Отменить", 14, t.wash, weight=700, w=84, align="right", lh=20
            ),
        )
        p.add(sn)
        y += 124
        nb = nav_bar(t, content, 0, y=0, w=340)
        nb.x, nb.y = 812, y - 124
        p.add(nb)
        y += 40
        p.h = y
        n.add(p)
    for q in n.kids:
        q.h = max(k.h for k in n.kids)
    n.w = len(modes) * (PW + gapx)
    n.h = max(k.h for k in n.kids)
    return n


def states_sheet(pal_or_none, content, themes, title="States"):
    set_theme(themes["light"])
    modes = [m for m in MODES if m in themes]
    n = frame(0, 0, 10, 10, name="states sheet")
    y = 0
    for m in modes:
        t = themes[m]
        x = 0
        n.add(
            text(
                0,
                y,
                f"{title} · {'светлая' if m == 'light' else 'тёмная'}",
                28,
                "#111111",
                font="heading",
                weight=700,
                w=800,
                lh=34,
            )
        )
        y += 52
        for fn in STATE_SCREENS:
            s = fn(t, content)
            s.x, s.y = x, y + 28
            state_names = {
                "Loading (skeleton)": "Загрузка (скелетон)",
                "Empty": "Пусто",
                "Error": "Ошибка",
                "Offline (cached)": "Офлайн (кэш)",
                "Long text & big numbers": "Длинный текст и большие числа",
                "List": "Список",
            }
            n.add(
                text(
                    x,
                    y,
                    state_names.get(s.p["name"], s.p["name"]),
                    14,
                    "#333333",
                    weight=600,
                    w=390,
                    lh=18,
                    name="label",
                ),
                s,
            )
            x += PHONE_W + 36
        y += 28 + H + 70
        n.w = max(n.w, x)
    n.h = y
    return n
