#!/usr/bin/env python3
"""Editable FigCraft reconstruction of the chosen «Дневник» direction.

Outputs design/figcraft/{desktop,phone}-{light,dark}.figcraft + .png.
Every screen is a named frame; every message, card and panel is a named layer.
"""
import json
import pathlib
import sys

DESIGN = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DESIGN / "source" / "scripts"))

from _ir import frame, rect, ellipse, text, icon, set_theme  # noqa: E402
from _backend_fig import FigScript, run_figcraft  # noqa: E402
from _model import Theme  # noqa: E402
from _lib import Palette  # noqa: E402

C = json.loads((DESIGN / "source" / "content.json").read_text(encoding="utf-8"))
OUT = DESIGN / "figcraft"
OUT.mkdir(exist_ok=True)

FONTS = {
    "heading": {"family": "Lora", "fallback": "Georgia, serif", "weight": 600},
    "body": {"family": "Golos Text", "fallback": "system-ui, sans-serif"},
    "mono": {"family": "IBM Plex Mono", "fallback": "monospace"},
}
RADIUS = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 20, "full": 9999}

PAL = Palette.load(DESIGN / "source" / "palette.json")


def colors(mode):
    c = PAL.all_colors(mode)
    return {
        "mode": mode,
        "board": "#E9DFCC" if mode == "light" else "#100D0A",
        "bg": c["background"], "surface": c["card"], "surface2": c["surface2"],
        "ink": c["onSurface"], "muted": c["onSurfaceVariant"], "line": c["outlineVariant"],
        "line2": c["paperRule"], "primary": c["primary"], "onPrimary": c["onPrimary"],
        "accent": c["tertiary"], "success": c["success"], "danger": c["error"],
        "fictionBg": c["fictionBg"], "fictionLine": c["fictionLine"],
        "userBubble": c["userBubble"], "userBubbleBorder": c["userBubbleBorder"],
        "errorBg": c["errorContainer"], "errorLine": c["error"],
        "shadow": "#00000022" if mode == "light" else "#00000066",
    }


LIGHT = colors("light")
DARK = colors("dark")


def theme_for(p):
    return Theme(p["mode"], p, FONTS, RADIUS, "airy", "soft", {}, "Дневник")


def T(x, y, s, size, color, font="body", weight=400, w=None, align="left", lh=None, lines=1, italic=False, name=None):
    return text(x, y, s, size, color, font=font, weight=weight, w=w, align=align, lh=lh, lines=lines, italic=italic, name=name)


def avatar(x, y, s, p):
    f = frame(x, y, s, s, fill="#E7D3B3", radius=s / 2, clip=True, name="avatar · Мира")
    f.add(ellipse(s * .08, s * .72, s * .84, s * .5, fill="#3E5A43"))
    f.add(rect(s * .44, s * .52, s * .12, s * .2, fill="#D9B48F"))
    f.add(ellipse(s * .2, s * .1, s * .6, s * .44, fill="#4A3226"))
    f.add(ellipse(s * .23, s * .22, s * .54, s * .62, fill="#EBC7A5"))
    f.add(ellipse(s * .38, s * .42, s * .045, s * .045, fill="#2B2118"))
    f.add(ellipse(s * .58, s * .42, s * .045, s * .045, fill="#2B2118"))
    f.add(rect(s * .45, s * .56, s * .11, s * .018, fill="#8A4A3A", radius=1))
    f.add(ellipse(s * .72, s * .6, s * .04, s * .04, fill="#C99A4A"))
    return f


def button(x, y, w, h, label, p, kind="primary", size=10, name=None):
    fill, fg, stroke = {
        "primary": (p["primary"], p["onPrimary"], None),
        "outline": (p["surface"], p["ink"], p["line"]),
        "danger": (p["surface"], p["danger"], p["danger"]),
        "soft": (p["surface2"], p["ink"], p["line"]),
    }[kind]
    f = frame(x, y, w, h, fill=fill, radius=8, stroke=stroke, name=name or f"button · {label}")
    f.add(T(6, (h - size) / 2 - 1, label, size, fg, weight=600, w=w - 12, align="center", lh=size + 4))
    return f


def pill(x, y, w, h, label, p, kind="neutral", size=9):
    fill, fg, stroke = {
        "up": (p["success"], p["onPrimary"], None),
        "down": (p["danger"], p["onPrimary"], None),
        "fiction": (p["fictionBg"], p["primary"], p["fictionLine"]),
        "news": (p["surface2"], p["primary"], p["line"]),
        "neutral": (p["surface2"], p["muted"], p["line"]),
    }[kind]
    f = frame(x, y, w, h, fill=fill, radius=h / 2, stroke=stroke, name=f"pill · {label}")
    f.add(T(4, (h - size) / 2 - 1, label, size, fg, weight=600, w=w - 8, align="center", lh=size + 3))
    return f


def field(x, y, w, label, value, p, helper=None, error=False, size=10.5):
    f = frame(x, y, w, 60, fill=None, name=f"field · {label}")
    f.add(T(0, 0, label.upper(), 8.5, p["muted"], weight=600, lh=11))
    box = frame(0, 13, w, 32, fill=p["surface2"], stroke=p["danger"] if error else p["line"], radius=8, name="input")
    box.add(T(10, 8, value, size, p["ink"], w=w - 20, lh=14))
    f.add(box)
    if helper:
        f.add(T(0, 48, helper, 8.5, p["danger"] if error else p["muted"], w=w, lh=11))
    return f


def slider(x, y, w, label, value, lo, hi, low, high, p, hint=None):
    f = frame(x, y, w, 64, fill=None, name=f"slider · {label}")
    f.add(T(0, 0, label, 10.5, p["ink"], weight=600, lh=14))
    f.add(T(w - 40, 0, f"{value}%", 10.5, p["primary"], weight=600, w=40, align="right", lh=14))
    if hint:
        f.add(T(0, 16, hint, 8.5, p["muted"], w=w, lh=11))
    ty = 36
    f.add(rect(0, ty, w, 4, fill=p["line2"], radius=2, name="track"))
    bx, bw = w * lo / 100, w * (hi - lo) / 100
    f.add(rect(bx, ty - 2, bw, 8, fill=p["primary"], radius=3, opacity=0.12, name="allowed range"))
    f.add(rect(0, ty, w * value / 100, 4, fill=p["primary"], radius=2, name="fill"))
    f.add(rect(bx, ty - 4, 1, 12, fill=p["primary"], opacity=0.5, name="min mark"))
    f.add(rect(w * hi / 100, ty - 4, 1, 12, fill=p["primary"], opacity=0.5, name="max mark"))
    f.add(ellipse(w * value / 100 - 7, ty - 3, 14, 14, fill=p["surface"], stroke=p["primary"], sw=2, name="thumb"))
    f.add(T(0, ty + 8, f"допустимо {lo}–{hi}%", 8, p["muted"], lh=10))
    f.add(T(0, ty + 20, low, 8, p["muted"], lh=10))
    f.add(T(w - 40, ty + 20, high, 8, p["muted"], w=40, align="right", lh=10))
    return f


def fact_row(x, y, w, s, p, compact=False):
    h = 34 if compact else 44
    f = frame(x, y, w, h, fill=None, name="fact")
    f.add(T(0, 0, s["text"], 9.5 if compact else 11, p["ink"], w=w - 26, lh=13 if compact else 14, lines=2))
    f.add(T(0, 24 if compact else 30, s["meta"], 7.5 if compact else 8.5, p["muted"], lh=10))
    f.add(icon(w - 18, 2, 13, "trash", p["muted"]))
    f.add(rect(0, h - 1, w, 1, fill=p["line2"]))
    return f


def story_card(x, y, w, h, s, p):
    f = frame(x, y, w, h, fill=p["fictionBg"], stroke=p["fictionLine"], radius=10, name="story card")
    f.add(T(10, 8, s["date"], 8.5, p["primary"], weight=600, lh=11))
    f.add(T(10, 22, s["title"], 11.5, p["ink"], font="heading", weight=600, w=w - 20, lh=15, lines=2))
    f.add(T(10, 52, s["text"], 9.5, p["muted"], w=w - 20, lh=13, lines=2))
    return f


def news_item(x, y, w, h, it, p, compact=False):
    f = frame(x, y, w, h, fill=p["surface"], stroke=p["line"], radius=10, name=f"news item · {it['source']}")
    f.add(T(12, 10, it["source"], 9, p["ink"], weight=600, lh=12))
    f.add(T(w - 100, 10, it["date"], 9, p["muted"], font="mono", w=88, align="right", lh=12))
    f.add(T(12, 26, it["title"], 12.5 if compact else 13.5, p["ink"], font="heading", weight=600, w=w - 24, lh=17, lines=2))
    f.add(button(12, h - 34, 80, 24, "Обсудить", p, "primary", size=9))
    f.add(T(100, h - 28, "Оригинал ↗", 9, p["primary"], weight=600, lh=12))
    return f


def mood_card(x, y, p, w=260):
    f = frame(x, y, w, 90, fill=p["surface"], stroke=p["line"], radius=12, name="mood card")
    f.add(T(13, 12, "СЕЙЧАС", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(w - 55, 12, "62%", 11, p["primary"], weight=600, w=40, align="right", lh=12))
    f.add(T(13, 30, "🌤", 30, p["ink"], lh=32))
    f.add(T(55, 32, "спокойная радость", 15, p["ink"], font="heading", weight=600, lh=18))
    f.add(T(55, 54, "настроение · радость", 9.5, p["muted"], lh=12))
    f.add(rect(13, 72, w - 26, 3, fill=p["line2"], radius=2))
    f.add(rect(13, 72, (w - 26) * 0.62, 3, fill=p["primary"], radius=2))
    return f


def emotions_card(x, y, w, h, p, collapsed=False):
    f = frame(x, y, w, h, fill=p["surface"], stroke=p["line"], radius=12, name="emotions card")
    f.add(T(13, 12, "ЭМОЦИОНАЛЬНЫЙ ФОН", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(w - 55, 12, "Показать" if collapsed else "Скрыть", 10, p["primary"], weight=600, w=42, align="right", lh=12))
    if collapsed:
        f.add(T(13, 38, "Фон скрыт. Интерес и доверие не видны, пока панель закрыта.", 9, p["muted"], w=w - 26, lh=12, lines=2))
        return f
    for i, e in enumerate(C["emotions"]):
        yy = 32 + i * 24
        f.add(T(13, yy, e["label"], 9.5, p["muted"], lh=12))
        f.add(rect(75, yy + 4, 120, 4, fill=p["line2"], radius=2))
        f.add(rect(75, yy + 4, 120 * e["value"] / 100, 4, fill=e["color"], radius=2))
        f.add(T(w - 42, yy, f"{e['value']}%", 9, p["ink"], font="mono", w=30, align="right", lh=12))
    f.add(T(13, 184, C["emotionNotes"]["interest"], 9, p["muted"], w=w - 26, lh=12, lines=2))
    f.add(T(13, 214, C["emotionNotes"]["trust"], 9, p["muted"], w=w - 26, lh=12, lines=2))
    return f


def fiction_block(x, y, p):
    f = frame(x, y, 560, 76, fill=p["fictionBg"], stroke=p["fictionLine"], radius=9, name="fiction block")
    f.add(T(10, 6, "ВЫМЫСЕЛ", 8, p["primary"], weight=700, lh=10))
    f.add(T(76, 6, "личная история · не новость", 8, p["muted"], lh=10))
    f.add(T(10, 22, "Утром в ящик возврата кто-то положил открытку вместо книги. На ней — наш маяк и подпись «вернусь весной».", 13, p["ink"], font="heading", w=540, lh=18, lines=2, italic=True, name="fiction text"))
    return f


def char_message(x, y, p, body, fiction=False, after=None, feedback=None):
    h = 200 if fiction else 100
    f = frame(x, y, 600, h, fill=None, name="message · Mira")
    f.add(avatar(0, 0, 30, p))
    f.add(T(38, 0, "Мира", 13, p["ink"], font="heading", weight=600, lh=16))
    f.add(T(79, 2, "12:32" if fiction else "12:37", 9, p["muted"], font="mono", lh=12))
    f.add(T(38, 18, body, 14.5, p["ink"], font="heading", w=560, lh=21, lines=2, name="message body"))
    if fiction:
        f.add(fiction_block(38, 66, p))
        if after:
            f.add(T(38, 150, after, 14.5, p["ink"], font="heading", w=560, lh=21))
        f.add(pill(38, 176, 62, 22, "👍 3", p, "up", 9))
        f.add(pill(106, 176, 62, 22, "👎 0", p, "neutral", 9))
    else:
        f.add(pill(38, 66, 62, 22, "👍 2", p, "up", 9))
        f.add(pill(106, 66, 62, 22, "👎 0", p, "neutral", 9))
    return f


def user_bubble(x, y, w, h, s, time, p):
    f = frame(x, y, w, h, fill=p["userBubble"], stroke=p["userBubbleBorder"], radius=14, name=f"message · user {time}")
    f.add(T(12, 8, s, 13.5, p["ink"], w=w - 24, lh=19, lines=2))
    f.add(T(w - 42, h - 16, time, 8.5, p["muted"], w=30, align="right", lh=10))
    return f


def news_card(x, y, p):
    f = frame(x, y, 648, 150, fill=p["surface"], stroke=p["line"], radius=10, name="news card")
    f.add(rect(0, 0, 3, 150, fill=p["primary"]))
    f.add(T(14, 10, "НОВОСТЬ", 8, p["primary"], weight=700, lh=10))
    f.add(T(74, 9, "Клопс", 9.5, p["ink"], weight=600, lh=12))
    f.add(T(534, 9, "7 декабря, 14:02", 9, p["muted"], font="mono", w=100, align="right", lh=12))
    f.add(T(14, 28, "На выходных в Калининграде обещают до +18 °C и ветер до 20 м/с", 15.5, p["ink"], font="heading", weight=600, w=620, lh=20, lines=2, name="news title"))
    f.add(T(14, 70, "Синоптики предупреждают о сильных порывах с моря. На набережной просят убрать лёгкие летние конструкции.", 11.5, p["muted"], w=620, lh=16, lines=2))
    f.add(button(14, 118, 80, 26, "Обсудить", p, "primary", size=9))
    f.add(T(106, 124, "Оригинал на Клопсе ↗", 9.5, p["primary"], weight=600, lh=12))
    return f


def error_card(x, y, p):
    f = frame(x, y, 600, 72, fill=p["errorBg"], stroke=p["errorLine"], radius=10, name="error retry")
    f.add(icon(12, 16, 17, "alert", p["danger"]))
    f.add(T(34, 10, "Не удалось получить ответ", 11.5, p["danger"], weight=600, lh=14))
    f.add(T(34, 26, "Модель не ответила за 30 секунд. Твоё сообщение сохранено.", 9.5, p["muted"], w=430, lh=12, lines=2))
    f.add(button(494, 20, 90, 26, "Повторить", p, "outline", size=9))
    return f


def typing(x, y, p):
    f = frame(x, y, 200, 28, fill=None, name="typing indicator")
    f.add(avatar(0, 0, 24, p))
    f.add(frame(32, 0, 160, 28, fill=p["surface2"], stroke=p["line"], radius=20))
    f.add(T(44, 7, "Мира печатает…", 9.5, p["muted"], italic=True, lh=12))
    return f


def chat_head(x, y, p):
    f = frame(x, y, 700, 56, fill=p["surface"], name="chat head")
    f.add(T(26, 12, "ПЕРЕПИСКА", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(26, 26, "Мира", 22, p["ink"], font="heading", weight=600, lh=26))
    f.add(T(550, 34, "● отвечает обычно за минуту", 10, p["muted"], w=150, align="right", lh=14))
    return f


def composer(x, y, p):
    f = frame(x, y, 700, 80, fill=p["surface"], name="composer")
    f.add(rect(0, 0, 700, 1, fill=p["line2"]))
    f.add(ellipse(26, 22, 34, 34, fill=p["surface"], stroke=p["line"]))
    f.add(icon(34, 30, 18, "plus", p["muted"]))
    f.add(frame(70, 22, 540, 38, fill=p["surface2"], stroke=p["line"], radius=10, name="composer input"))
    f.add(T(84, 32, "Написать Мире…", 12, p["muted"], lh=16))
    f.add(frame(622, 22, 38, 38, fill=p["primary"], radius=10, name="send button"))
    f.add(icon(632, 32, 18, "chev-r", p["onPrimary"]))
    return f


def panel_memory(x, y, w, h, p):
    f = frame(x, y, w, h, fill=p["surface"], name="panel · memory")
    f.add(T(18, 18, "ЗНАНИЕ О ТЕБЕ", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(18, 32, "Память", 23, p["ink"], font="heading", weight=600, lh=28))
    f.add(T(18, 62, "9 фактов · 3 истории", 10.5, p["muted"], lh=14))
    gy = 92
    for sec in C["memory"]["sections"]:
        f.add(T(18, gy, sec["title"].upper(), 10, p["muted"], weight=600, lh=13))
        for i, it in enumerate(sec["items"]):
            f.add(fact_row(18, gy + 18 + i * 46, w - 36, it, p))
        gy += 18 + len(sec["items"]) * 46 + 14
    sy = gy + 4
    f.add(T(18, sy, "ЛИЧНЫЕ ИСТОРИИ МИРЫ", 10, p["muted"], weight=600, lh=13))
    f.add(T(18, sy + 16, C["memory"]["storiesNote"], 8.5, p["muted"], w=w - 36, lh=11, lines=2))
    for i, s in enumerate(C["memory"]["stories"]):
        f.add(story_card(18, sy + 44 + i * 86, w - 36, 80, s, p))
    return f


def panel_news(x, y, w, h, p):
    f = frame(x, y, w, h, fill=p["surface"], name="panel · news")
    f.add(T(18, 18, "RSS ГОРОДА", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(18, 32, "Новости Калининграда", 23, p["ink"], font="heading", weight=600, lh=28))
    f.add(T(18, 62, C["news"]["sourceNote"], 10.5, p["muted"], lh=14))
    for i, it in enumerate(C["news"]["items"]):
        f.add(news_item(18, 92 + i * 110, w - 36, 100, it, p))
    return f


def panel_style(x, y, w, h, p):
    f = frame(x, y, w, h, fill=p["surface"], name="panel · style")
    f.add(T(18, 18, "АДАПТАЦИЯ", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(18, 32, "Стиль общения", 23, p["ink"], font="heading", weight=600, lh=28))
    f.add(T(18, 62, C["style"]["intro"], 10.5, p["muted"], w=w - 36, lh=14, lines=2))
    for i, s in enumerate(C["style"]["params"]):
        f.add(slider(18, 96 + i * 90, w - 36, s["label"], s["value"], s["min"], s["max"], s["low"], s["high"], p, s["hint"]))
    cy = 470
    f.add(T(18, cy, "ЧТО ИЗМЕНИЛОСЬ И ПОЧЕМУ", 10, p["muted"], weight=600, lh=13))
    for i, ch in enumerate(C["style"]["changes"]):
        yy = cy + 18 + i * 28
        f.add(T(18, yy, ch["param"], 9.5, p["ink"], weight=600, lh=12))
        f.add(T(100, yy, ch["delta"], 9.5, p["success"], font="mono", weight=600, lh=12))
        f.add(T(140, yy, ch["why"], 8.5, p["muted"], w=w - 160, lh=11, lines=1))
    f.add(T(18, cy + 136, C["style"]["lastAdapted"], 8.5, p["muted"], lh=11))
    f.add(button(18, cy + 160, w - 36, 34, "Сбросить адаптацию", p, "danger", size=10))
    return f


def panel_settings(x, y, w, h, p):
    f = frame(x, y, w, h, fill=p["surface"], name="panel · settings summary")
    f.add(T(18, 18, "КОНФИГУРАЦИЯ", 9.5, p["muted"], weight=600, lh=12))
    f.add(T(18, 32, "Настройки", 23, p["ink"], font="heading", weight=600, lh=28))
    f.add(T(18, 62, "Провайдеры и источники", 10.5, p["muted"], lh=14))
    rows = [("LLM", "подключён"), ("RSS", "3 источника"), ("Jev · порог", "0.75")]
    for i, (a, b) in enumerate(rows):
        yy = 100 + i * 40
        f.add(T(18, yy, a, 10.5, p["muted"], lh=14))
        f.add(T(w - 120, yy, b, 10.5, p["ink"], weight=600, w=100, align="right", lh=14))
        f.add(rect(18, yy + 28, w - 36, 1, fill=p["line2"]))
    f.add(button(18, 240, w - 36, 36, "Открыть настройки", p, "primary", size=11))
    return f


def settings_modal(p):
    m = frame(0, 0, 800, 760, fill=p["surface"], stroke=p["line"], radius=16, shadow=("#00000055", 30, 90), name="modal · settings")
    m.add(T(24, 20, "КОНФИГУРАЦИЯ", 9.5, p["muted"], weight=600, lh=12))
    m.add(T(24, 36, "Настройки", 27, p["ink"], font="heading", weight=600, lh=32))
    m.add(icon(760, 22, 18, "close", p["muted"]))
    # LLM
    m.add(T(24, 90, "Провайдер LLM", 12, p["ink"], weight=600, lh=15))
    m.add(T(24, 108, "OpenAI-совместимый endpoint, который пишет ответы Миры.", 9.5, p["muted"], w=740, lh=12))
    m.add(field(24, 130, 740, "URL", "https://api.openai.com/v1/chat/completions", p))
    m.add(field(24, 190, 360, "API-ключ", "sk-••••••••••••••••7Q2f", p))
    m.add(field(404, 190, 360, "Модель", "gpt-4o-mini", p))
    # RSS
    m.add(T(24, 270, "RSS-источники", 12, p["ink"], weight=600, lh=15))
    m.add(T(24, 288, "Лента города персонажа. Можно добавить или удалить источник.", 9.5, p["muted"], w=740, lh=12))
    for i, r in enumerate(C["settings"]["rss"]):
        yy = 310 + i * 30
        m.add(icon(24, yy + 2, 13, "tag", p["primary"]))
        m.add(T(46, yy, r["name"], 9.5, p["ink"], weight=600, lh=12))
        m.add(T(46, yy + 13, r["url"], 8, p["muted"], font="mono", w=580, lh=10))
        m.add(icon(760, yy + 2, 13, "trash", p["muted"]))
        m.add(rect(24, yy + 25, 740, 1, fill=p["line2"]))
    m.add(field(24, 408, 620, "Добавить источник", "https://example.ru/rss", p))
    m.add(button(656, 421, 108, 32, "Добавить", p, "outline", size=9))
    # evaluator
    m.add(T(24, 480, "Модель-оценщик эмоционального фона", 12, p["ink"], weight=600, lh=15))
    m.add(T(24, 498, "Считает, как реплики влияют на эмоции. Обычно Jev.", 9.5, p["muted"], w=740, lh=12))
    m.add(field(24, 520, 740, "URL", "https://api.jev.ai/v1/score", p))
    m.add(field(24, 580, 360, "API-ключ", "jev-••••••••••••••••3F8a", p))
    m.add(T(404, 580, "ПОРОГ УВЕРЕННОСТИ", 8.5, p["muted"], weight=600, lh=11))
    m.add(T(404, 594, "0.75", 20, p["ink"], font="heading", weight=600, lh=24))
    m.add(rect(404, 624, 360, 4, fill=p["line2"], radius=2))
    m.add(rect(404, 624, 270, 4, fill=p["primary"], radius=2))
    m.add(ellipse(404 + 270 - 7, 621, 14, 14, fill=p["surface"], stroke=p["primary"], sw=2))
    m.add(T(24, 654, "Ниже порога изменение настроения не применяется.", 8.5, p["muted"], w=740, lh=11))
    # footer
    m.add(rect(0, 700, 800, 1, fill=p["line"]))
    m.add(button(540, 722, 100, 36, "Отмена", p, "outline", size=10))
    m.add(button(656, 722, 120, 36, "Сохранить", p, "primary", size=10))
    m.x, m.y = 280, 140
    return m


def desktop_app(p, tab):
    app = frame(0, 0, 1360, 1040, fill=p["surface"], radius=18, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name=f"app · {tab}")
    # top bar
    top = frame(0, 0, 1360, 62, fill=p["surface2"], name="top bar")
    top.add(rect(0, 61, 1360, 1, fill=p["line"]))
    top.add(ellipse(20, 14, 34, 34, fill=p["fictionBg"], stroke=p["fictionLine"]))
    top.add(icon(28, 22, 18, "sparkle", p["primary"]))
    top.add(T(64, 15, "Фонарь", 19, p["ink"], font="heading", weight=600, lh=22))
    top.add(T(64, 37, "разговор, в котором есть город", 10.5, p["muted"], lh=14))
    top.add(T(1080, 24, "+14° · ветер     7 декабря     12:40", 11, p["muted"], w=250, align="right", lh=14))
    app.add(top)
    # left column
    left = frame(0, 62, 300, 978, fill=p["surface2"], name="left column · character")
    left.add(rect(299, 0, 1, 978, fill=p["line"]))
    left.add(avatar(98, 24, 104, p))
    left.add(T(20, 138, "Мира", 28, p["ink"], font="heading", weight=600, w=260, align="center", lh=32))
    left.add(T(20, 174, "● Калининград · библиотекарь", 11, p["muted"], w=260, align="center", lh=15))
    left.add(T(20, 194, C["character"]["bio"], 11.5, p["muted"], w=260, lh=17, lines=3))
    left.add(mood_card(20, 258, p))
    left.add(T(20, 363, "ЖУРНАЛ НАСТРОЕНИЯ", 9.5, p["muted"], weight=600, lh=12))
    for i, row in enumerate(C["character"]["moodLog"][:4]):
        yy = 383 + i * 30
        left.add(T(20, yy, row["time"], 9.5, p["muted"], font="mono", lh=12))
        left.add(T(52, yy, row["emotion"], 9.5, p["ink"], weight=600, lh=12))
        left.add(T(106, yy, row["delta"], 9.5, p["success"] if row["delta"].startswith("+") else p["danger"], font="mono", weight=600, lh=12))
        left.add(T(20, yy + 13, row["reason"], 9, p["muted"], w=250, lh=11, lines=1))
    left.add(emotions_card(20, 508, 260, 250, p, collapsed=(tab == "style")))
    app.add(left)
    # center
    center = frame(300, 62, 700, 978, fill=p["surface"], name="center column · chat")
    center.add(chat_head(0, 0, p))
    center.add(rect(0, 55, 700, 1, fill=p["line2"]))
    center.add(T(26, 68, "СЕГОДНЯ, 7 ДЕКАБРЯ", 9.5, p["muted"], w=160, align="center", lh=12))
    center.add(rect(26, 74, 180, 1, fill=p["line"]))
    center.add(rect(300, 74, 374, 1, fill=p["line"]))
    center.add(char_message(26, 88, p, "Привет. День был тихий: до обеда выдали пять книг, после обеда читальный зал почти пустой.", fiction=True, after="Я оставила её на стойке. Пусть живёт."))
    center.add(user_bubble(314, 294, 360, 44, "Звучит как начало рассказа. А что нового в городе?", "12:35", p))
    center.add(news_card(26, 346, p))
    center.add(char_message(26, 508, p, "Вот это по-нашему: солнце и ветер в один день. Если пойдёшь на набережную — держи шапку, Балтика не прощает самонадеянности.", fiction=False))
    center.add(user_bubble(404, 608, 270, 38, "А ты сама пойдёшь?", "12:38", p))
    center.add(error_card(26, 654, p))
    center.add(user_bubble(444, 734, 230, 38, "Не спеши, я подожду.", "12:40", p))
    center.add(typing(26, 782, p))
    center.add(composer(0, 898, p))
    app.add(center)
    # right
    right = frame(1000, 62, 360, 978, fill=p["surface"], name="right column · context")
    right.add(rect(0, 0, 1, 978, fill=p["line"]))
    right.add(rect(0, 0, 360, 42, fill=p["surface2"]))
    right.add(rect(0, 41, 360, 1, fill=p["line"]))
    tabs = [("Память", 18, 52), ("Новости", 80, 60), ("Стиль", 146, 40), ("Настройки", 196, 80)]
    active = {"memory": "Память", "news": "Новости", "style": "Стиль", "settings": "Настройки"}[tab]
    for label, tx, tw in tabs:
        col = p["primary"] if label == active else p["muted"]
        right.add(T(tx, 14, label, 10.5, col, weight=600, w=tw, lh=14))
        if label == active:
            right.add(rect(tx, 38, tw, 2, fill=p["primary"], radius=1))
    if tab == "memory":
        right.add(panel_memory(0, 42, 360, 936, p))
    elif tab == "news":
        right.add(panel_news(0, 42, 360, 936, p))
    elif tab == "style":
        right.add(panel_style(0, 42, 360, 936, p))
    else:
        right.add(panel_settings(0, 42, 360, 936, p))
    app.add(right)
    if tab == "settings":
        app.add(rect(0, 62, 1360, 978, fill="#100D0A", opacity=0.5, name="scrim"))
        app.add(settings_modal(p))
    return app


# ---------------------------------------------------------------- phone

def phone_status(app, p):
    app.add(T(24, 14, "12:40", 11, p["ink"], weight=600, lh=14))
    app.add(T(330, 14, "▮▮▮", 10, p["muted"], w=40, align="right", lh=14))


def phone_top(p, back=False, title=None):
    f = frame(0, 0, 390, 60, fill=p["surface"], name="top bar")
    f.add(rect(0, 59, 390, 1, fill=p["line2"]))
    if back:
        f.add(icon(16, 20, 20, "back", p["ink"]))
        f.add(T(115, 22, title, 17, p["ink"], font="heading", weight=600, w=160, align="center", lh=21))
        f.add(icon(354, 20, 20, "more", p["muted"]))
    else:
        f.add(avatar(16, 10, 38, p))
        f.add(T(64, 12, "Мира", 16, p["ink"], font="heading", weight=600, lh=19))
        f.add(T(64, 32, "● онлайн · Калининград", 9.5, p["muted"], lh=12))
        f.add(T(316, 18, "☺", 18, p["muted"], lh=20))
        f.add(T(348, 18, "☰", 18, p["muted"], lh=20))
    return f


def phone_tabbar(p, active="Чат"):
    f = frame(0, 0, 390, 64, fill=p["surface2"], name="bottom tab bar")
    f.add(rect(0, 0, 390, 1, fill=p["line"]))
    items = [("Чат", "inbox"), ("Память", "archive"), ("Новости", "requests"), ("Стиль", "filter"), ("Ещё", "more")]
    for i, (label, ic) in enumerate(items):
        x = i * 78
        col = p["primary"] if label == active else p["muted"]
        f.add(icon(x + 30, 12, 18, ic, col))
        f.add(T(x, 34, label, 8.5, col, weight=600, w=78, align="center", lh=11))
    return f



def phone_char_message(x, y, p):
    f = frame(x, y, 362, 150, fill=None, name="message · Mira")
    f.add(avatar(0, 0, 26, p))
    f.add(T(32, 0, "Мира", 12, p["ink"], font="heading", weight=600, lh=15))
    f.add(T(70, 2, "12:32", 8, p["muted"], font="mono", lh=10))
    f.add(T(32, 16, "Привет. День был тихий: до обеда выдали пять книг, после обеда читальный зал почти пустой.", 12.5, p["ink"], font="heading", w=330, lh=18, lines=2, name="message body"))
    fb = frame(32, 58, 330, 64, fill=p["fictionBg"], stroke=p["fictionLine"], radius=8, name="fiction block")
    fb.add(T(8, 6, "ВЫМЫСЕЛ", 7, p["primary"], weight=700, lh=9))
    fb.add(T(64, 6, "личная история", 7, p["muted"], lh=9))
    fb.add(T(8, 20, "Утром в ящик возврата кто-то положил открытку вместо книги. На ней — наш маяк и подпись «вернусь весной».", 10.5, p["ink"], font="heading", w=314, lh=14, lines=2, italic=True, name="fiction text"))
    f.add(fb)
    f.add(pill(32, 130, 52, 20, "👍 3", p, "up", 8))
    f.add(pill(90, 130, 52, 20, "👎 0", p, "neutral", 8))
    return f


def phone_error_card(x, y, p):
    f = frame(x, y, 362, 64, fill=p["errorBg"], stroke=p["errorLine"], radius=10, name="error retry")
    f.add(icon(10, 14, 15, "alert", p["danger"]))
    f.add(T(30, 8, "Не удалось получить ответ", 10, p["danger"], weight=600, lh=12))
    f.add(T(30, 22, "Модель не ответила за 30 секунд.", 8.5, p["muted"], w=220, lh=11, lines=1))
    f.add(button(278, 16, 74, 24, "Повторить", p, "outline", size=8))
    return f

def phone_chat_content(p):
    f = frame(0, 0, 390, 626, fill=p["surface"], name="chat")
    f.add(T(95, 20, "СЕГОДНЯ, 7 ДЕКАБРЯ", 8.5, p["muted"], w=200, align="center", lh=10))
    f.add(rect(20, 26, 68, 1, fill=p["line"]))
    f.add(rect(302, 26, 68, 1, fill=p["line"]))
    f.add(phone_char_message(14, 88, p))
    f.add(user_bubble(76, 250, 300, 40, "Звучит как начало рассказа. А что нового в городе?", "12:35", p))
    f.add(news_item(14, 298, 362, 120, C["news"]["items"][0], p, compact=True))
    f.add(user_bubble(150, 428, 226, 34, "А ты сама пойдёшь?", "12:38", p))
    f.add(phone_error_card(14, 472, p))
    f.add(user_bubble(180, 548, 196, 34, "Не спеши, я подожду.", "12:40", p))
    f.add(typing(14, 594, p))
    return f


def phone_composer(p):
    f = frame(0, 0, 390, 50, fill=p["surface"], name="composer")
    f.add(rect(0, 0, 390, 1, fill=p["line2"]))
    f.add(ellipse(14, 8, 32, 32, fill=p["surface2"], stroke=p["line"]))
    f.add(icon(22, 16, 16, "plus", p["muted"]))
    f.add(frame(54, 8, 264, 34, fill=p["surface2"], stroke=p["line"], radius=10, name="composer input"))
    f.add(T(66, 16, "Написать Мире…", 10, p["muted"], lh=14))
    f.add(frame(326, 8, 34, 34, fill=p["primary"], radius=10, name="send button"))
    f.add(icon(334, 16, 16, "chev-r", p["onPrimary"]))
    return f


def phone_chat_screen(p):
    app = frame(0, 0, 390, 844, fill=p["surface"], radius=38, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name="phone · chat")
    phone_status(app, p)
    top = phone_top(p)
    top.x, top.y = 0, 44
    app.add(top)
    chat = phone_chat_content(p)
    chat.x, chat.y = 0, 104
    app.add(chat)
    comp = phone_composer(p)
    comp.x, comp.y = 0, 730
    app.add(comp)
    tabs = phone_tabbar(p, "Чат")
    tabs.x, tabs.y = 0, 780
    app.add(tabs)
    return app


def phone_character_screen(p):
    app = phone_chat_screen(p)
    app.p["name"] = "phone · character sheet"
    app.add(rect(0, 44, 390, 800, fill="#100D0A", opacity=0.4, name="scrim"))
    sheet = frame(0, 0, 390, 604, fill=p["surface"], radius=24, shadow=("#00000055", -18, 50), name="sheet · character")
    sheet.add(rect(175, 12, 40, 4, fill=p["line"], radius=2, name="grabber"))
    sheet.add(avatar(20, 30, 56, p))
    sheet.add(T(88, 36, "Мира", 20, p["ink"], font="heading", weight=600, lh=24))
    sheet.add(T(88, 60, "Калининград · библиотекарь", 9, p["muted"], lh=11))
    sheet.add(icon(350, 36, 18, "close", p["muted"]))
    sheet.add(T(20, 100, C["character"]["bio"], 9.5, p["muted"], w=350, lh=13, lines=2))
    sheet.add(mood_card(20, 150, p, 350))
    sheet.add(T(20, 246, "ЖУРНАЛ НАСТРОЕНИЯ", 8.5, p["muted"], weight=600, lh=10))
    for i, row in enumerate(C["character"]["moodLog"][:3]):
        yy = 264 + i * 28
        sheet.add(T(20, yy, row["time"], 8.5, p["muted"], font="mono", lh=10))
        sheet.add(T(48, yy, row["emotion"], 8.5, p["ink"], weight=600, lh=10))
        sheet.add(T(100, yy, row["delta"], 8.5, p["success"] if row["delta"].startswith("+") else p["danger"], font="mono", weight=600, lh=10))
        sheet.add(T(20, yy + 11, row["reason"], 8, p["muted"], w=340, lh=10, lines=1))
    sheet.add(T(20, 366, "ЭМОЦИОНАЛЬНЫЙ ФОН", 8.5, p["muted"], weight=600, lh=10))
    sheet.add(T(330, 366, "Скрыть", 9, p["primary"], weight=600, w=40, align="right", lh=10))
    for i, e in enumerate(C["emotions"]):
        yy = 384 + i * 22
        sheet.add(T(20, yy, e["label"], 8.5, p["muted"], lh=10))
        sheet.add(rect(78, yy + 3, 230, 4, fill=p["line2"], radius=2))
        sheet.add(rect(78, yy + 3, 230 * e["value"] / 100, 4, fill=e["color"], radius=2))
        sheet.add(T(330, yy, f"{e['value']}%", 8, p["ink"], font="mono", w=30, align="right", lh=10))
    sheet.add(T(20, 530, C["emotionNotes"]["interest"], 8, p["muted"], w=350, lh=10, lines=1))
    sheet.add(T(20, 552, C["emotionNotes"]["trust"], 8, p["muted"], w=350, lh=10, lines=1))
    sheet.x, sheet.y = 0, 240
    app.add(sheet)
    return app


def phone_memory_screen(p):
    app = frame(0, 0, 390, 844, fill=p["surface"], radius=38, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name="phone · memory")
    phone_status(app, p)
    top = phone_top(p, True, "Память")
    top.x, top.y = 0, 44
    app.add(top)
    body = frame(0, 104, 390, 676, fill=p["surface"], name="content · memory")
    body.add(T(16, 14, "Память", 22, p["ink"], font="heading", weight=600, lh=26))
    body.add(T(16, 42, "9 фактов · 3 истории", 9, p["muted"], lh=11))
    gy = 66
    for sec in C["memory"]["sections"]:
        body.add(T(16, gy, sec["title"].upper(), 8.5, p["muted"], weight=600, lh=10))
        for i, it in enumerate(sec["items"]):
            body.add(fact_row(16, gy + 14 + i * 36, 358, it, p, compact=True))
        gy += 14 + len(sec["items"]) * 36 + 10
    body.add(T(16, gy, "ЛИЧНЫЕ ИСТОРИИ", 8.5, p["muted"], weight=600, lh=10))
    for i, s in enumerate(C["memory"]["stories"][:2]):
        body.add(story_card(16, gy + 16 + i * 72, 358, 64, s, p))
    app.add(body)
    tabs = phone_tabbar(p, "Память")
    tabs.x, tabs.y = 0, 780
    app.add(tabs)
    return app


def phone_news_screen(p):
    app = frame(0, 0, 390, 844, fill=p["surface"], radius=38, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name="phone · news")
    phone_status(app, p)
    top = phone_top(p, True, "Новости")
    top.x, top.y = 0, 44
    app.add(top)
    body = frame(0, 104, 390, 676, fill=p["surface"], name="content · news")
    body.add(T(16, 14, "Новости", 22, p["ink"], font="heading", weight=600, lh=26))
    body.add(T(16, 42, C["news"]["sourceNote"], 9, p["muted"], w=358, lh=11))
    for i, it in enumerate(C["news"]["items"]):
        body.add(news_item(16, 66 + i * 108, 358, 98, it, p, compact=True))
    app.add(body)
    tabs = phone_tabbar(p, "Новости")
    tabs.x, tabs.y = 0, 780
    app.add(tabs)
    return app


def phone_style_screen(p):
    app = frame(0, 0, 390, 844, fill=p["surface"], radius=38, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name="phone · style")
    phone_status(app, p)
    top = phone_top(p, True, "Стиль")
    top.x, top.y = 0, 44
    app.add(top)
    body = frame(0, 104, 390, 676, fill=p["surface"], name="content · style")
    body.add(T(16, 14, "Стиль общения", 22, p["ink"], font="heading", weight=600, lh=26))
    body.add(T(16, 42, "Границы — что Мире комфортно", 9, p["muted"], lh=11))
    for i, s in enumerate(C["style"]["params"]):
        body.add(slider(16, 66 + i * 86, 358, s["label"], s["value"], s["min"], s["max"], s["low"], s["high"], p, s["hint"]))
    body.add(T(16, 416, "ЧТО ИЗМЕНИЛОСЬ И ПОЧЕМУ", 8.5, p["muted"], weight=600, lh=10))
    for i, ch in enumerate(C["style"]["changes"]):
        yy = 432 + i * 24
        body.add(T(16, yy, ch["param"], 8.5, p["ink"], weight=600, lh=10))
        body.add(T(96, yy, ch["delta"], 8.5, p["success"], font="mono", weight=600, lh=10))
        body.add(T(130, yy, ch["why"], 7.5, p["muted"], w=244, lh=9, lines=1))
    body.add(button(16, 542, 358, 34, "Сбросить адаптацию", p, "danger", size=9))
    app.add(body)
    tabs = phone_tabbar(p, "Стиль")
    tabs.x, tabs.y = 0, 780
    app.add(tabs)
    return app


def phone_settings_screen(p):
    app = frame(0, 0, 390, 844, fill=p["surface"], radius=38, stroke=p["line"], clip=True, shadow=(p["shadow"], 22, 60), name="phone · settings")
    phone_status(app, p)
    top = phone_top(p, True, "Настройки")
    top.x, top.y = 0, 44
    app.add(top)
    body = frame(0, 104, 390, 676, fill=p["surface"], name="content · settings")
    body.add(T(16, 14, "Настройки", 22, p["ink"], font="heading", weight=600, lh=26))
    body.add(T(16, 42, "Провайдеры и источники", 9, p["muted"], lh=11))
    body.add(T(16, 70, "Провайдер LLM", 10.5, p["ink"], weight=600, lh=13))
    body.add(field(16, 86, 358, "URL", "https://api.openai.com/v1/chat/completions", p, size=9))
    body.add(field(16, 136, 358, "API-ключ", "sk-••••••••7Q2f", p, size=9))
    body.add(field(16, 186, 358, "Модель", "gpt-4o-mini", p, size=9))
    body.add(T(16, 252, "RSS-источники", 10.5, p["ink"], weight=600, lh=13))
    for i, r in enumerate(C["settings"]["rss"]):
        yy = 270 + i * 26
        body.add(icon(16, yy + 2, 12, "tag", p["primary"]))
        body.add(T(34, yy, r["name"], 8.5, p["ink"], weight=600, lh=10))
        body.add(T(34, yy + 11, r["url"], 7, p["muted"], font="mono", w=300, lh=9))
        body.add(icon(354, yy + 2, 12, "trash", p["muted"]))
    body.add(field(16, 358, 300, "Добавить источник", "https://example.ru/rss", p, size=8))
    body.add(button(324, 371, 50, 30, "+", p, "outline", size=12))
    body.add(T(16, 426, "Модель-оценщик", 10.5, p["ink"], weight=600, lh=13))
    body.add(field(16, 442, 358, "URL", "https://api.jev.ai/v1/score", p, size=9))
    body.add(field(16, 492, 358, "API-ключ", "jev-••••••••3F8a", p, size=9))
    body.add(T(16, 544, "ПОРОГ УВЕРЕННОСТИ", 8, p["muted"], weight=600, lh=10))
    body.add(T(16, 556, "0.75", 18, p["ink"], font="heading", weight=600, lh=22))
    body.add(rect(16, 586, 358, 4, fill=p["line2"], radius=2))
    body.add(rect(16, 586, 268, 4, fill=p["primary"], radius=2))
    body.add(ellipse(16 + 268 - 7, 583, 14, 14, fill=p["surface"], stroke=p["primary"], sw=2))
    body.add(T(16, 602, "Ниже порога изменение не применяется.", 8, p["muted"], w=358, lh=10))
    app.add(body)
    tabs = phone_tabbar(p, "Ещё")
    tabs.x, tabs.y = 0, 780
    app.add(tabs)
    return app


PHONE_SCREENS = [
    ("01 · Чат", phone_chat_screen),
    ("02 · Персонаж", phone_character_screen),
    ("03 · Память", phone_memory_screen),
    ("04 · Новости", phone_news_screen),
    ("05 · Стиль", phone_style_screen),
    ("06 · Настройки", phone_settings_screen),
]


def swatches(p, x, y):
    f = frame(x, y, 6 * 64, 80, fill=None, name="palette swatches")
    items = [("bg", p["bg"]), ("surface", p["surface"]), ("text", p["ink"]), ("primary", p["primary"]), ("accent", p["accent"]), ("fiction", p["fictionBg"])]
    for i, (label, col) in enumerate(items):
        xx = i * 64
        f.add(ellipse(xx, 0, 44, 44, fill=col, stroke=p["line"]))
        f.add(T(xx - 6, 52, label, 9.5, p["ink"], weight=600, w=56, align="center", lh=12))
        f.add(T(xx - 6, 66, col, 8.5, p["muted"], font="mono", w=56, align="center", lh=10))
    return f


def board_desktop(p):
    root = frame(0, 0, 2810, 2460, fill=p["board"], name="board · desktop")
    root.add(T(30, 30, "ВАРИАНТ 01 · " + ("СВЕТЛАЯ ТЕМА" if p["mode"] == "light" else "ТЁМНАЯ ТЕМА"), 10.5, p["muted"], weight=600, lh=13))
    root.add(T(30, 50, "Дневник", 58, p["ink"], font="heading", weight=600, lh=64))
    root.add(T(30, 120, "тёплая, редакторская, неторопливая: бумага, серифы и один терракотовый акцент", 20, p["primary"], font="heading", italic=True, lh=26))
    root.add(T(30, 152, "Переписка как личная корреспонденция: ответы Миры набраны серифом, реплики пользователя — как записки на кремовой бумаге, новости — как газетные вырезки. Личная история внутри ответа получает штамп «вымысел», поэтому её невозможно перепутать с проверяемой новостью.", 14.5, p["muted"], w=1320, lh=22, lines=3))
    root.add(swatches(p, 2100, 40))
    root.add(T(2100, 130, "Lora — заголовки и реплики Миры · Golos Text — интерфейс · IBM Plex Mono — время и числа", 10, p["muted"], w=680, align="right", lh=14))
    frames = [("memory", "01 · ЧАТ + ПАМЯТЬ"), ("news", "02 · ЧАТ + НОВОСТИ"), ("style", "03 · ЧАТ + СТИЛЬ"), ("settings", "04 · НАСТРОЙКИ")]
    for i, (tab, label) in enumerate(frames):
        x = 30 + (i % 2) * 1386
        y = 250 + (i // 2) * 1066
        root.add(T(x, y - 22, label, 10, p["muted"], weight=600, lh=13))
        app = desktop_app(p, tab)
        app.x, app.y = x, y
        root.add(app)
    return root


def board_phone(p):
    root = frame(0, 0, 2496, 1230, fill=p["board"], name="board · phone")
    root.add(T(30, 30, "ВАРИАНТ 01 · ТЕЛЕФОН · " + ("СВЕТЛАЯ ТЕМА" if p["mode"] == "light" else "ТЁМНАЯ ТЕМА"), 10.5, p["muted"], weight=600, lh=13))
    root.add(T(30, 50, "Дневник", 58, p["ink"], font="heading", weight=600, lh=64))
    root.add(T(30, 120, "чат на весь экран; персонаж — нижний лист; память, новости, стиль и настройки — полноэкранные листы", 20, p["primary"], font="heading", italic=True, lh=26))
    root.add(T(30, 152, "На телефоне остаётся только разговор; всё остальное приходит по запросу. Нижняя навигация — пять целей, активная подпись и индикатор.", 14.5, p["muted"], w=1320, lh=22, lines=2))
    root.add(swatches(p, 1900, 40))
    root.add(T(1900, 130, "Lora · Golos Text · IBM Plex Mono", 10, p["muted"], w=560, align="right", lh=14))
    for i, (label, fn) in enumerate(PHONE_SCREENS):
        x = 30 + i * 408
        y = 250
        root.add(T(x, y - 22, label, 10, p["muted"], weight=600, lh=13))
        app = fn(p)
        app.x, app.y = x, y
        root.add(app)
    return root


def build(name, root, p):
    set_theme(theme_for(p))
    fs = FigScript()
    fs.add_sheet(root, theme_for(p), bg=p["board"], margin=0, name=name)
    fp, pp = run_figcraft(fs, OUT, name, png_scale=0.5)
    print("wrote", fp)
    print("wrote", pp)


def main():
    for mode, p in (("light", LIGHT), ("dark", DARK)):
        build(f"desktop-{mode}", board_desktop(p), p)
        build(f"phone-{mode}", board_phone(p), p)


if __name__ == "__main__":
    main()
