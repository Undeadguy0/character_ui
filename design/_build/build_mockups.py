#!/usr/bin/env python3
"""Variant 1 — «Дневник»: warm paper, serif letters, editorial news clippings."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import C, ROOT, e, icon, write, shoot, mood_log_rows, emotion_rows  # noqa: E402

NAME = "mockups"
TITLE = "Дневник"
MOOD = "тёплая, редакторская, неторопливая: бумага, серифы и один терракотовый акцент"
PITCH = (
    "Переписка как личная корреспонденция: ответы Миры набраны серифом, реплики пользователя — "
    "как записки на кремовой бумаге, новости — как газетные вырезки. Личная история внутри ответа "
    "получает штамп «вымысел», поэтому её невозможно перепутать с проверяемой новостью."
)
TRAITS = ["Lora + Golos Text", "радиусы 10–18", "воздушно", "тёплая бумага", "штамп «вымысел»"]

LIGHT = {
    "bg": "#F4EEE2", "surface": "#FFFCF6", "surface2": "#F8F1E3", "ink": "#241F18",
    "muted": "#665C4E", "line": "#DED3BF", "line2": "#EAE1D1", "primary": "#A8452B",
    "onPrimary": "#FFF9F2", "accent": "#3E5A43", "danger": "#A33024", "warn": "#8A5A00",
    "fictionBg": "#FBF2DE", "fictionLine": "#B98A3E", "board": "#E9DFCC",
}
DARK = {
    "bg": "#181410", "surface": "#241F19", "surface2": "#2B241D", "ink": "#F3EBDD",
    "muted": "#B7AA97", "line": "#3C342A", "line2": "#332C24", "primary": "#E68C70",
    "onPrimary": "#2A100A", "accent": "#A8C49A", "danger": "#FF9A8A", "warn": "#E9BE72",
    "fictionBg": "#2E2719", "fictionLine": "#C79A4C", "board": "#100D0A",
}


def vars(theme):
    p = LIGHT if theme == "light" else DARK
    return "".join(f"--{k}:{v};" for k, v in p.items())


AVATAR = """<svg viewBox="0 0 96 96" width="100%" height="100%" role="img" aria-label="Портрет Миры">
<circle cx="48" cy="48" r="48" fill="#E7D3B3"/>
<path d="M10 96c2-20 17-30 38-30s36 10 38 30" fill="#3E5A43"/>
<path d="M43 54h10v14a5 5 0 0 1-10 0z" fill="#D9B48F"/>
<ellipse cx="48" cy="42" rx="19" ry="22" fill="#EBC7A5"/>
<path d="M29 44c0-18 9-27 19-27s19 9 19 27c-5-8-10-12-19-12s-14 4-19 12Z" fill="#4A3226"/>
<path d="M29 42c-2 12 1 22 6 27M67 42c2 12-1 22-6 27" stroke="#4A3226" stroke-width="5" fill="none" stroke-linecap="round"/>
<circle cx="41" cy="43" r="1.7" fill="#2B2118"/><circle cx="55" cy="43" r="1.7" fill="#2B2118"/>
<path d="M43 51c2 2 8 2 10 0" stroke="#8A4A3A" stroke-width="1.6" fill="none" stroke-linecap="round"/>
<circle cx="35" cy="49" r="3.2" fill="#D98C74" opacity=".35"/><circle cx="61" cy="49" r="3.2" fill="#D98C74" opacity=".35"/>
<circle cx="71" cy="58" r="2.1" fill="#C99A4A"/>
</svg>"""

LANTERN = """<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
<path d="M9 3h6"/><path d="M10 3v2h4V3"/><path d="M7 7h10v9a5 5 0 0 1-5 5 5 5 0 0 1-5-5z"/><path d="M9.5 11.5c1.5-1.6 3.5-1.6 5 0"/><path d="M12 15v2"/></svg>"""


def mini_avatar(size=30):
    return f'<span class="mini-ava" style="width:{size}px;height:{size}px">{AVATAR}</span>'


def feedback(m, compact=False):
    f = m["feedback"]
    up_cls = " active up" if f.get("chosen") == "up" else ""
    down_cls = " active down" if f.get("chosen") == "down" else ""
    hint = "" if compact else '<span class="fb-hint">Оценить ответ</span>'
    return (
        f'<div class="feedback"><button class="fb{up_cls}" aria-label="Полезный ответ">{icon("up", 14)}<b>{f["up"]}</b></button>'
        f'<button class="fb{down_cls}" aria-label="Неудачный ответ">{icon("down", 14)}<b>{f["down"]}</b></button>{hint}</div>'
    )


def msg_user(m, compact=False):
    return (
        f'<div class="msg user{" compact" if compact else ""}"><div class="bubble">'
        f'<p>{e(m["text"])}</p><span class="time">{e(m["time"])}</span></div></div>'
    )


def msg_char(m, compact=False):
    fiction = ""
    if m.get("fiction"):
        f = m["fiction"]
        fiction = (
            f'<div class="fiction"><span class="stamp">вымысел</span>'
            f'<div class="fiction-head">{icon("sparkles", 13)}<b>{e(f["label"])}</b><span class="fiction-note">{e(f["note"])}</span></div>'
            f'<p>{e(f["text"])}</p></div>'
        )
    after = f'<p class="after">{e(m["after"])}</p>' if m.get("after") else ""
    return (
        f'<div class="msg char{" compact" if compact else ""}">'
        f'<div class="msg-ava">{mini_avatar(30 if not compact else 26)}</div>'
        f'<div class="msg-main"><div class="msg-meta"><b>{e(m["name"])}</b><span class="time">{e(m["time"])}</span></div>'
        f'<p class="body">{e(m["text"])}</p>{fiction}{after}{feedback(m, compact)}</div></div>'
    )


def msg_news(m, compact=False):
    return (
        f'<div class="msg news{" compact" if compact else ""}"><div class="news-card">'
        f'<div class="news-top"><span class="news-tag">новость</span><span class="src">{e(m["source"])}</span>'
        f'<span class="date">{e(m["date"])}</span></div>'
        f'<h3>{e(m["title"])}</h3><p class="snippet">{e(m["snippet"])}</p>'
        f'<div class="news-actions"><button class="btn solid sm">{e(m["discuss"])}</button>'
        f'<a class="src-link" href="#">{e(m["original"])} {icon("external", 12)}</a></div></div></div>'
    )


def msg_error(m, compact=False):
    return (
        f'<div class="msg error{" compact" if compact else ""}"><div class="err-card">'
        f'<span class="err-ico">{icon("alert", 17)}</span><div class="err-copy"><b>{e(m["title"])}</b>'
        f'<span>{e(m["body"])}</span></div><button class="btn outline sm">{icon("refresh", 13)} {e(m["retry"])}</button></div></div>'
    )


def msg_typing(m, compact=False):
    return (
        f'<div class="msg typing{" compact" if compact else ""}"><span class="typing-ava">{mini_avatar(24)}</span>'
        f'<span class="typing-pill"><span class="dots"><i></i><i></i><i></i></span>{e(m["text"])}</span></div>'
    )


def chat_messages(compact=False, limit=None, pick=None):
    msgs = C["chat"]["messages"]
    if pick is not None:
        msgs = [msgs[i] for i in pick]
    elif limit:
        msgs = msgs[-limit:]
    out = []
    if not compact:
        out.append(f'<div class="date-divider"><span>{e(C["chat"]["dateLabel"])}</span></div>')
    for m in msgs:
        k = m["kind"]
        if k == "user":
            out.append(msg_user(m, compact))
        elif k == "character":
            out.append(msg_char(m, compact))
        elif k == "news":
            out.append(msg_news(m, compact))
        elif k == "error":
            out.append(msg_error(m, compact))
        elif k == "typing":
            out.append(msg_typing(m, compact))
    return "".join(out)


def mood_card():
    ch = C["character"]
    return f"""
    <div class="mood-card">
      <div class="mood-line"><span class="eyebrow">Сейчас</span><span class="mood-pct">{ch["mood"]["value"]}%</span></div>
      <div class="mood-main"><span class="mood-emoji" aria-hidden="true">{ch["mood"]["emoji"]}</span>
        <div><div class="mood-label">{e(ch["mood"]["label"])}</div><div class="mood-sub">настроение · {e(ch["mood"]["key"])}</div></div></div>
      <div class="mood-bar"><span style="width:{ch["mood"]["value"]}%"></span></div>
    </div>"""


def emotions_card(collapsed=False):
    if collapsed:
        return """
        <div class="emotions collapsed">
          <div class="emo-head"><span class="eyebrow">Эмоциональный фон</span></div>
          <div class="emo-collapsed"><span>Скрыт</span><button class="text-btn" aria-expanded="false">Показать</button></div>
        </div>"""
    return f"""
    <div class="emotions">
      <div class="emo-head"><span class="eyebrow">Эмоциональный фон</span><button class="text-btn" aria-expanded="true">Скрыть</button></div>
      {emotion_rows()}
      <p class="emo-note">{e(C["emotionNotes"]["interest"])}</p>
      <p class="emo-note">{e(C["emotionNotes"]["trust"])}</p>
    </div>"""


def profile_column(collapsed_emotions=False, compact=False):
    ch = C["character"]
    return f"""
    <aside class="side">
      <div class="profile">
        <div class="ava-ring">{AVATAR}</div>
        <h1>{e(ch["name"])}</h1>
        <div class="sub"><span class="status-dot"></span>{e(ch["city"])} · {e(ch["role"])}</div>
        <p class="bio">{e(ch["bio"])}</p>
      </div>
      {mood_card()}
      <div class="log">
        <div class="eyebrow">Журнал настроения</div>
        {mood_log_rows(4)}
      </div>
      {emotions_card(collapsed_emotions)}
    </aside>"""


def chat_column(compact=False):
    return f"""
    <main class="chat">
      <div class="chat-head">
        <div><div class="eyebrow">Переписка</div><h2>{e(C["character"]["name"])}</h2></div>
        <div class="chat-meta"><span class="status-dot"></span>отвечает обычно за минуту</div>
      </div>
      <div class="msgs{" compact" if compact else ""}">{chat_messages(compact)}</div>
      <div class="composer">
        <button class="round-btn" aria-label="Добавить">{icon("plus", 18)}</button>
        <div class="input" role="textbox" aria-label="Написать Мире">{e(C["chat"]["composerPlaceholder"])}</div>
        <button class="send" aria-label="Отправить">{icon("send", 17)}</button>
      </div>
    </main>"""


def memory_panel():
    mem = C["memory"]
    groups = ""
    for sec in mem["sections"]:
        rows = "".join(
            f'<div class="fact"><div class="fact-copy"><p>{e(it["text"])}</p><span>{e(it["meta"])}</span></div>'
            f'<button class="del" aria-label="{e(mem["deleteLabel"])}" title="Удалить">{icon("trash", 14)}</button></div>'
            for it in sec["items"]
        )
        groups += f'<section class="mem-group"><h4>{e(sec["title"])}<span>{len(sec["items"])}</span></h4>{rows}</section>'
    stories = "".join(
        f'<article class="story"><div class="story-date">{e(s["date"])}</div><h5>{e(s["title"])}</h5><p>{e(s["text"])}</p>'
        f'<span class="story-tag">{icon("sparkles", 11)} вымысел</span></article>'
        for s in mem["stories"]
    )
    return f"""
      <div class="panel-scroll">
        <div class="panel-head"><div class="eyebrow">Знание о тебе</div><h2>Память</h2>
          <p class="panel-intro">9 фактов · 3 истории</p></div>
        {groups}
        <section class="stories"><h4>{e(mem["storiesTitle"])}<span class="fiction-chip">вымысел</span></h4>
          <p class="panel-intro">{e(mem["storiesNote"])}</p>{stories}</section>
      </div>"""


def news_panel():
    n = C["news"]
    items = "".join(
        f'<article class="news-item"><div class="news-top"><span class="src">{e(it["source"])}</span>'
        f'<span class="date">{e(it["date"])}</span></div><h4>{e(it["title"])}</h4>'
        f'<div class="news-actions"><button class="btn solid sm">{e(n["discuss"])}</button>'
        f'<a class="src-link" href="#">{e(n["originalPrefix"])} {e(it["source"])} {icon("external", 12)}</a></div></article>'
        for it in n["items"]
    )
    return f"""
      <div class="panel-scroll">
        <div class="panel-head"><div class="eyebrow">RSS города</div><h2>{e(n["title"])}</h2>
          <p class="panel-intro">{e(n["sourceNote"])}</p></div>
        <div class="news-list">{items}</div>
      </div>"""


def slider(key, label, value, lo, hi, low, high, hint):
    return f"""
      <div class="slider-block">
        <div class="shead"><span class="slabel">{e(label)}</span><span class="sval">{value}%</span></div>
        <p class="shint">{e(hint)}</p>
        <div class="strack" style="--v:{value}%;--lo:{lo}%;--hi:{hi}%">
          <span class="sband"></span><span class="sfill"></span>
          <span class="smark lo"></span><span class="smark hi"></span><span class="sthum"></span>
        </div>
        <div class="srange"><span>допустимо</span><b>{lo}–{hi}%</b></div>
        <div class="sends"><span>{e(low)}</span><span>{e(high)}</span></div>
      </div>"""


def style_panel(collapsed_emotions=False):
    st = C["style"]
    sliders = "".join(slider(p["key"], p["label"], p["value"], p["min"], p["max"], p["low"], p["high"], p["hint"]) for p in st["params"])
    changes = "".join(
        f'<div class="change"><span class="ch-param">{e(c["param"])}</span><span class="ch-delta">{e(c["delta"])}</span>'
        f'<span class="ch-why">{e(c["why"])}</span></div>'
        for c in st["changes"]
    )
    return f"""
      <div class="panel-scroll">
        <div class="panel-head"><div class="eyebrow">Адаптация</div><h2>{e(st["title"])}</h2>
          <p class="panel-intro">{e(st["intro"])}</p></div>
        {sliders}
        <section class="changes"><div class="eyebrow">{e(st["changesTitle"])}</div>{changes}
          <p class="last-adapted">{e(st["lastAdapted"])}</p></section>
        <button class="btn outline danger full">{icon("refresh", 14)} {e(st["reset"])}</button>
        <p class="panel-intro small">{e(st["resetHint"])}</p>
      </div>"""


def settings_summary():
    s = C["settings"]
    return f"""
      <div class="panel-scroll">
        <div class="panel-head"><div class="eyebrow">Конфигурация</div><h2>Настройки</h2>
          <p class="panel-intro">Провайдеры и источники</p></div>
        <div class="sum-row"><span>LLM</span><b>подключён</b><span class="ok-dot"></span></div>
        <div class="sum-row"><span>RSS</span><b>3 источника</b></div>
        <div class="sum-row"><span>Jev · порог</span><b>0.75</b></div>
        <button class="btn solid full">Открыть настройки</button>
      </div>"""


def settings_modal():
    s = C["settings"]
    rss = "".join(
        f'<div class="rss-row"><span class="rss-ico">{icon("rss", 14)}</span><div><b>{e(r["name"])}</b><span>{e(r["url"])}</span></div>'
        f'<button class="del" aria-label="Удалить {e(r["name"])}">{icon("trash", 14)}</button></div>'
        for r in s["rss"]
    )
    return f"""
    <div class="scrim"></div>
    <div class="modal" role="dialog" aria-modal="true" aria-label="Настройки">
      <div class="modal-head"><div><div class="eyebrow">Конфигурация</div><h2>{e(s["title"])}</h2></div>
        <button class="icon-btn" aria-label="Закрыть">{icon("x", 18)}</button></div>
      <div class="modal-body">
        <section class="form-sec">
          <h3>{e(s["llmTitle"])}</h3><p class="hint">{e(s["llmHint"])}</p>
          <label>URL<input value="{e(s["llm"]["url"])}"></label>
          <div class="two"><label>{e(s["llm"]["keyLabel"])}<input value="{e(s["llm"]["key"])}" type="password"></label>
            <label>{e(s["llm"]["modelLabel"])}<input value="{e(s["llm"]["model"])}"></label></div>
        </section>
        <section class="form-sec">
          <h3>{e(s["rssTitle"])}</h3><p class="hint">{e(s["rssHint"])}</p>
          {rss}
          <div class="rss-add"><input placeholder="{e(s["rssAddPlaceholder"])}"><button class="btn outline sm">{icon("plus", 13)} {e(s["add"])}</button></div>
        </section>
        <section class="form-sec">
          <h3>{e(s["evaluatorTitle"])}</h3><p class="hint">{e(s["evaluatorHint"])}</p>
          <label>URL<input value="{e(s["evaluator"]["url"])}"></label>
          <div class="two"><label>{e(s["evaluator"]["keyLabel"])}<input value="{e(s["evaluator"]["key"])}" type="password"></label>
            <label>{e(s["evaluator"]["thresholdLabel"])} <b class="thr">{s["evaluator"]["threshold"]}</b><input value="0.75"></label></div>
          <div class="thr-track"><span style="width:75%"></span><i style="left:75%"></i></div>
          <p class="hint">{e(s["evaluator"]["thresholdHint"])}</p>
        </section>
      </div>
      <div class="modal-foot"><button class="btn ghost">{e(s["cancel"])}</button><button class="btn solid">{e(s["save"])}</button></div>
    </div>"""


def tabs(active):
    names = ["Память", "Новости", "Стиль", "Настройки"]
    counts = {"Память": "9", "Новости": "4", "Стиль": "", "Настройки": ""}
    out = []
    for n in names:
        cls = "tab active" if n == active else "tab"
        cnt = f'<span class="count">{counts[n]}</span>' if counts[n] else ""
        out.append(f'<button class="{cls}">{e(n)}{cnt}</button>')
    return f'<div class="tabs" role="tablist">{"".join(out)}</div>'


def panel_column(tab):
    body = {"memory": memory_panel, "news": news_panel, "style": lambda: style_panel(True), "settings": settings_summary}[tab]()
    return f'<aside class="panel">{tabs({"memory": "Память", "news": "Новости", "style": "Стиль", "settings": "Настройки"}[tab])}{body}</aside>'


def desktop_app(tab="memory"):
    modal = settings_modal() if tab == "settings" else ""
    return f"""
    <div class="app desk">
      <header class="top">
        <div class="brand"><span class="logo">{LANTERN}</span><div><div class="wordmark">Фонарь</div>
          <div class="tagline">разговор, в котором есть город</div></div></div>
        <div class="top-meta"><span class="weather">+14° · ветер</span><span class="sep"></span><span>7 декабря</span><span class="sep"></span><span>12:40</span></div>
      </header>
      <div class="cols">
        {profile_column(collapsed_emotions=(tab == "style"))}
        {chat_column()}
        {panel_column(tab)}
      </div>
      {modal}
    </div>"""


# ---------------------------------------------------------------- phone

def phone_status():
    return """
    <div class="statusbar"><span>12:40</span><span class="sb-icons">
      <svg width="15" height="11" viewBox="0 0 15 11" fill="currentColor" aria-hidden="true"><rect x="0" y="7" width="2.5" height="4" rx=".6"/><rect x="4" y="5" width="2.5" height="6" rx=".6"/><rect x="8" y="2.5" width="2.5" height="8.5" rx=".6"/><rect x="12" y="0" width="2.5" height="11" rx=".6"/></svg>
      <svg width="15" height="11" viewBox="0 0 15 11" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M1 3.5a9.5 9.5 0 0 1 13 0"/><path d="M3.5 6.2a6 6 0 0 1 8 0"/><path d="M6.2 8.8a2.4 2.4 0 0 1 2.6 0"/></svg>
      <svg width="22" height="11" viewBox="0 0 22 11" fill="none" aria-hidden="true"><rect x=".6" y=".6" width="18" height="9.8" rx="2.6" stroke="currentColor" stroke-opacity=".5"/><rect x="2.2" y="2.2" width="13.5" height="6.6" rx="1.4" fill="currentColor"/><path d="M20.3 4v3" stroke="currentColor" stroke-opacity=".5" stroke-width="1.4" stroke-linecap="round"/></svg>
    </span></div>"""


def phone_topbar(back=False, title=None):
    ch = C["character"]
    if back:
        return f"""
        <div class="p-top">
          <button class="icon-btn" aria-label="Назад">{icon("back", 20)}</button>
          <div class="p-title">{e(title)}</div>
          <button class="icon-btn" aria-label="Ещё">{icon("more", 20)}</button>
        </div>"""
    return f"""
    <div class="p-top chat-top">
      <div class="p-person"><span class="p-ava">{AVATAR}</span><div><b>{e(ch["name"])}</b><span><i class="status-dot"></i>{e(ch["status"])} · {e(ch["city"])}</span></div></div>
      <div class="p-actions"><button class="icon-btn" aria-label="Настроение">{icon("mood", 19)}</button><button class="icon-btn" aria-label="О Мире">{icon("menu", 19)}</button></div>
    </div>"""


def phone_tabbar(active="Чат"):
    items = [("Чат", "chat"), ("Память", "book"), ("Новости", "news"), ("Стиль", "sliders"), ("Ещё", "more")]
    out = []
    for label, ic in items:
        cls = "p-tab active" if label == active else "p-tab"
        out.append(f'<button class="{cls}">{icon(ic, 19)}<span>{e(label)}</span></button>')
    return f'<nav class="p-tabbar" aria-label="Разделы">{"".join(out)}</nav>'


def phone_chat_frame():
    return f"""
    <div class="screen">
      {phone_status()}
      {phone_topbar()}
      <div class="p-chat">{chat_messages(compact=True, pick=[1, 2, 3, 5, 6, 7, 8])}</div>
      <div class="p-composer"><button class="round-btn" aria-label="Добавить">{icon("plus", 17)}</button>
        <div class="input">Написать Мире…</div><button class="send" aria-label="Отправить">{icon("send", 15)}</button></div>
      {phone_tabbar("Чат")}
      <div class="homebar"></div>
    </div>"""


def phone_person_frame():
    return f"""
    <div class="screen">
      {phone_status()}
      <div class="p-chat dimmed">{chat_messages(compact=True, pick=[1, 2, 3, 5, 6])}</div>
      <div class="sheet-scrim"></div>
      <section class="sheet" aria-label="Панель персонажа">
        <span class="grabber"></span>
        <div class="sheet-head"><div class="sheet-person"><span class="sheet-ava">{AVATAR}</span>
          <div><h2>{e(C["character"]["name"])}</h2><p>{e(C["character"]["city"])} · {e(C["character"]["role"])}</p></div></div>
          <button class="icon-btn" aria-label="Закрыть">{icon("x", 18)}</button></div>
        <p class="sheet-bio">{e(C["character"]["bio"])}</p>
        {mood_card()}
        <div class="log"><div class="eyebrow">Журнал настроения</div>{mood_log_rows(3)}</div>
        {emotions_card()}
      </section>
      <div class="homebar"></div>
    </div>"""


def phone_memory_frame():
    mem = C["memory"]
    groups = ""
    for sec in mem["sections"]:
        rows = "".join(
            f'<div class="fact"><div class="fact-copy"><p>{e(it["text"])}</p><span>{e(it["meta"])}</span></div>'
            f'<button class="del" aria-label="Удалить">{icon("trash", 14)}</button></div>' for it in sec["items"])
        groups += f'<section class="mem-group"><h4>{e(sec["title"])}<span>{len(sec["items"])}</span></h4>{rows}</section>'
    stories = "".join(
        f'<article class="story"><div class="story-date">{e(s["date"])}</div><h5>{e(s["title"])}</h5><p>{e(s["text"])}</p>'
        f'<span class="story-tag">{icon("sparkles", 11)} вымысел</span></article>' for s in mem["stories"])
    return f"""
    <div class="screen">
      {phone_status()}
      {phone_topbar(back=True, title="Память")}
      <div class="p-body">
        <div class="p-pagehead"><h2>Память</h2><p>9 фактов · 3 личные истории</p></div>
        {groups}
        <section class="stories"><h4>Личные истории Миры<span class="fiction-chip">вымысел</span></h4>
          <p class="panel-intro">{e(mem["storiesNote"])}</p>{stories}</section>
      </div>
      {phone_tabbar("Память")}
      <div class="homebar"></div>
    </div>"""


def phone_news_frame():
    n = C["news"]
    items = "".join(
        f'<article class="news-item"><div class="news-top"><span class="src">{e(it["source"])}</span>'
        f'<span class="date">{e(it["date"])}</span></div><h4>{e(it["title"])}</h4>'
        f'<div class="news-actions"><button class="btn solid sm">Обсудить</button>'
        f'<a class="src-link" href="#">Читать {icon("external", 11)}</a></div></article>' for it in n["items"])
    return f"""
    <div class="screen">
      {phone_status()}
      {phone_topbar(back=True, title="Новости")}
      <div class="p-body">
        <div class="p-pagehead"><h2>Новости</h2><p>{e(n["sourceNote"])}</p></div>
        <div class="news-list">{items}</div>
      </div>
      {phone_tabbar("Новости")}
      <div class="homebar"></div>
    </div>"""


def phone_style_frame():
    st = C["style"]
    sliders = "".join(slider(p["key"], p["label"], p["value"], p["min"], p["max"], p["low"], p["high"], p["hint"]) for p in st["params"])
    changes = "".join(
        f'<div class="change"><span class="ch-param">{e(c["param"])}</span><span class="ch-delta">{e(c["delta"])}</span>'
        f'<span class="ch-why">{e(c["why"])}</span></div>' for c in st["changes"])
    return f"""
    <div class="screen">
      {phone_status()}
      {phone_topbar(back=True, title="Стиль")}
      <div class="p-body">
        <div class="p-pagehead"><h2>Стиль общения</h2><p>{e(st["intro"])}</p></div>
        {sliders}
        <section class="changes"><div class="eyebrow">{e(st["changesTitle"])}</div>{changes}</section>
        <button class="btn outline danger full">{icon("refresh", 14)} {e(st["reset"])}</button>
      </div>
      {phone_tabbar("Стиль")}
      <div class="homebar"></div>
    </div>"""


def phone_settings_frame():
    s = C["settings"]
    rss = "".join(
        f'<div class="rss-row"><span class="rss-ico">{icon("rss", 14)}</span><div><b>{e(r["name"])}</b><span>{e(r["url"])}</span></div>'
        f'<button class="del" aria-label="Удалить">{icon("trash", 14)}</button></div>' for r in s["rss"])
    return f"""
    <div class="screen">
      {phone_status()}
      {phone_topbar(back=True, title="Настройки")}
      <div class="p-body">
        <div class="p-pagehead"><h2>Настройки</h2><p>Провайдеры и источники</p></div>
        <section class="form-sec"><h3>{e(s["llmTitle"])}</h3><p class="hint">{e(s["llmHint"])}</p>
          <label>URL<input value="{e(s["llm"]["url"])}"></label>
          <label>{e(s["llm"]["keyLabel"])}<input value="{e(s["llm"]["key"])}" type="password"></label>
          <label>{e(s["llm"]["modelLabel"])}<input value="{e(s["llm"]["model"])}"></label></section>
        <section class="form-sec"><h3>{e(s["rssTitle"])}</h3>{rss}
          <div class="rss-add"><input placeholder="{e(s["rssAddPlaceholder"])}"><button class="btn outline sm">{icon("plus", 13)}</button></div></section>
        <section class="form-sec"><h3>{e(s["evaluatorTitle"])}</h3><p class="hint">{e(s["evaluatorHint"])}</p>
          <label>URL<input value="{e(s["evaluator"]["url"])}"></label>
          <label>{e(s["evaluator"]["keyLabel"])}<input value="{e(s["evaluator"]["key"])}" type="password"></label>
          <label>{e(s["evaluator"]["thresholdLabel"])} <b class="thr">0.75</b><input value="0.75"></label>
          <div class="thr-track"><span style="width:75%"></span><i style="left:75%"></i></div>
          <p class="hint">{e(s["evaluator"]["thresholdHint"])}</p></section>
      </div>
      {phone_tabbar("Ещё")}
      <div class="homebar"></div>
    </div>"""


PHONE_FRAMES = [
    ("01 · Чат", phone_chat_frame), ("02 · Персонаж", phone_person_frame),
    ("03 · Память", phone_memory_frame), ("04 · Новости", phone_news_frame),
    ("05 · Стиль", phone_style_frame), ("06 · Настройки", phone_settings_frame),
]


# ---------------------------------------------------------------- css

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:var(--board);}
body{font-family:'Golos Text',sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased;}
button,input{font:inherit;color:inherit}
button{background:none;border:0;cursor:pointer}
a{color:inherit;text-decoration:none}
.ic{flex:none;vertical-align:-2px}
.board{width:2810px;min-height:2460px;padding:30px 30px 36px;background:
  radial-gradient(900px 420px at 18% -8%,rgba(255,255,255,.55),transparent 60%),
  radial-gradient(700px 380px at 100% 0%,rgba(168,69,43,.06),transparent 60%),var(--board);}
.board-head{display:flex;justify-content:space-between;gap:40px;align-items:flex-end;padding:4px 6px 26px;border-bottom:1px solid var(--line);}
.bh-left{max-width:1320px}
.kicker{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);margin-bottom:10px}
.bh-left h1{font-family:'Lora',serif;font-weight:600;font-size:58px;line-height:1;letter-spacing:-.01em}
.bh-mood{font-family:'Lora',serif;font-style:italic;font-size:20px;color:var(--primary);margin-top:12px}
.bh-pitch{font-size:14.5px;line-height:1.55;color:var(--muted);margin-top:12px;max-width:980px}
.bh-right{display:flex;flex-direction:column;gap:16px;align-items:flex-end}
.swatches{display:flex;gap:14px}
.sw{width:64px;text-align:center}
.sw i{display:block;width:44px;height:44px;border-radius:50%;margin:0 auto 6px;border:1px solid rgba(0,0,0,.12)}
.sw b{display:block;font-size:9.5px;font-weight:600;letter-spacing:.04em}
.sw span{display:block;font-size:9px;color:var(--muted);letter-spacing:.03em}
.bh-fonts{font-size:11px;color:var(--muted);letter-spacing:.04em;text-align:right;line-height:1.6}
.bh-fonts b{color:var(--ink);font-weight:600}
.grid{display:grid;grid-template-columns:1360px 1360px;gap:26px;padding-top:24px}
figure{display:flex;flex-direction:column;gap:10px}
figcaption{display:flex;align-items:baseline;gap:10px;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding-left:4px}
figcaption b{color:var(--ink);font-weight:600}
figcaption .cap-theme{margin-left:auto;color:var(--primary);letter-spacing:.08em}

/* ---------- app shell ---------- */
.app{background:var(--surface);color:var(--ink);border:1px solid var(--line);overflow:hidden;position:relative}
.app.desk{width:1360px;height:1040px;border-radius:18px;box-shadow:0 26px 60px rgba(64,46,26,.16),0 2px 0 rgba(255,255,255,.6) inset;display:flex;flex-direction:column}
.top{height:62px;flex:none;display:flex;align-items:center;justify-content:space-between;padding:0 26px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,var(--surface),var(--surface2))}
.brand{display:flex;align-items:center;gap:11px}
.logo{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--fictionBg);border:1px solid var(--fictionLine);color:var(--primary)}
.wordmark{font-family:'Lora',serif;font-size:19px;font-weight:600;line-height:1.05}
.tagline{font-size:10.5px;color:var(--muted);letter-spacing:.03em}
.top-meta{display:flex;align-items:center;gap:12px;font-size:11.5px;color:var(--muted);letter-spacing:.04em}
.top-meta .sep{width:3px;height:3px;border-radius:50%;background:var(--line)}
.top-meta .weather{color:var(--accent);font-weight:600}
.cols{flex:1;min-height:0;display:grid;grid-template-columns:300px minmax(0,1fr) 360px}

/* ---------- side profile ---------- */
.side{background:var(--surface2);border-right:1px solid var(--line);padding:22px 20px;overflow:hidden;display:flex;flex-direction:column;gap:16px}
.profile{text-align:center}
.ava-ring{width:104px;height:104px;padding:4px;border-radius:50%;border:1px solid var(--fictionLine);margin:0 auto 12px;background:var(--surface)}
.ava-ring>svg{display:block;width:100%;height:100%;border-radius:50%}
.profile h1{font-family:'Lora',serif;font-size:28px;font-weight:600;letter-spacing:-.01em}
.profile .sub{display:flex;align-items:center;justify-content:center;gap:6px;font-size:11px;color:var(--muted);margin-top:3px}
.status-dot{width:6px;height:6px;border-radius:50%;background:var(--accent);display:inline-block;flex:none}
.bio{font-size:11.5px;line-height:1.55;color:var(--muted);margin-top:10px;text-align:left}
.eyebrow{font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:600}
.mood-card{border:1px solid var(--line);background:var(--surface);border-radius:12px;padding:12px 13px}
.mood-line{display:flex;justify-content:space-between;align-items:center}
.mood-pct{font-size:11px;font-weight:600;color:var(--primary)}
.mood-main{display:flex;align-items:center;gap:10px;margin-top:7px}
.mood-emoji{font-size:30px;line-height:1}
.mood-label{font-family:'Lora',serif;font-size:15px;font-weight:600}
.mood-sub{font-size:9.5px;color:var(--muted);letter-spacing:.03em;margin-top:2px}
.mood-bar{height:3px;border-radius:2px;background:var(--line2);margin-top:10px;overflow:hidden}
.mood-bar span{display:block;height:100%;background:linear-gradient(90deg,var(--fictionLine),var(--primary));border-radius:2px}
.log .eyebrow{margin-bottom:6px}
.log-row{display:grid;grid-template-columns:34px 54px 34px minmax(0,1fr);gap:4px;align-items:baseline;padding:5px 0;border-bottom:1px dotted var(--line);font-size:9.5px;line-height:1.3}
.log-row:last-child{border-bottom:0}
.lt{color:var(--muted);font-variant-numeric:tabular-nums}
.le{font-weight:600}
.ld{font-weight:700;font-variant-numeric:tabular-nums}
.ld.up{color:var(--accent)} .ld.down{color:var(--danger)}
.lr{color:var(--muted)}
.emotions{border:1px solid var(--line);background:var(--surface);border-radius:12px;padding:11px 12px}
.emo-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:7px}
.text-btn{font-size:10px;font-weight:600;color:var(--primary);border-bottom:1px solid currentColor;padding:0 0 1px}
.emo-row{display:grid;grid-template-columns:60px minmax(0,1fr) 30px;gap:7px;align-items:center;padding:2.5px 0;font-size:9.5px}
.el{color:var(--muted)}
.et{height:4px;border-radius:2px;background:var(--line2);overflow:hidden}
.ef{display:block;height:100%;border-radius:2px;background:var(--emo)}
.ev{text-align:right;font-variant-numeric:tabular-nums;font-weight:600;font-size:9px}
.emo-note{font-size:9px;line-height:1.4;color:var(--muted);margin-top:6px;border-top:1px dotted var(--line);padding-top:5px}
.emo-collapsed{display:flex;justify-content:space-between;align-items:center;padding:7px 0 1px;font-size:10px;color:var(--muted)}

/* ---------- chat ---------- */
.chat{display:flex;flex-direction:column;min-width:0;min-height:0;background:var(--surface)}
.chat-head{flex:none;display:flex;justify-content:space-between;align-items:flex-end;padding:16px 26px 13px;border-bottom:1px solid var(--line2)}
.chat-head h2{font-family:'Lora',serif;font-size:22px;font-weight:600;margin-top:2px}
.chat-meta{display:flex;align-items:center;gap:6px;font-size:10px;color:var(--muted);padding-bottom:2px}
.msgs{flex:1;min-height:0;overflow:hidden;padding:12px 26px 10px;display:flex;flex-direction:column;gap:12px;justify-content:flex-end;background:
  repeating-linear-gradient(180deg,transparent 0 27px,rgba(120,100,70,.045) 27px 28px);}
.date-divider{display:flex;justify-content:center;align-items:center;gap:10px;font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:2px 0}
.date-divider::before,.date-divider::after{content:"";height:1px;background:var(--line);flex:1;max-width:90px}
.msg.user{display:flex;justify-content:flex-end}
.msg.user .bubble{max-width:76%;background:#EFE2C6;border:1px solid #DFCDA8;border-radius:14px 14px 4px 14px;padding:9px 13px 7px;box-shadow:0 1px 0 rgba(255,255,255,.7) inset}
body.dark .msg.user .bubble{background:#3A2C1C;border-color:#54422B}
.msg.user p{font-size:13.5px;line-height:1.45}
.time{display:block;font-size:8.5px;color:var(--muted);margin-top:3px;text-align:right;letter-spacing:.04em}
.msg.char{display:flex;gap:10px;max-width:94%}
.msg-ava{flex:none;width:30px}
.mini-ava{display:block;border-radius:50%;overflow:hidden;border:1px solid var(--fictionLine);background:var(--surface2)}
.mini-ava svg{display:block;width:100%;height:100%}
.msg-main{min-width:0}
.msg-meta{display:flex;align-items:baseline;gap:8px;margin-bottom:3px}
.msg-meta b{font-family:'Lora',serif;font-size:13px;font-weight:600}
.msg-meta .time{display:inline;margin:0;font-size:9px}
.msg.char .body{font-family:'Lora',serif;font-size:14.5px;line-height:1.5}
.after{font-family:'Lora',serif;font-size:14.5px;line-height:1.5;margin-top:6px}
.fiction{position:relative;margin:8px 0 2px;padding:11px 13px 10px;background:var(--fictionBg);border:1px dashed var(--fictionLine);border-radius:9px}
.stamp{position:absolute;right:10px;top:-9px;transform:rotate(-3deg);font-size:8px;letter-spacing:.22em;text-transform:uppercase;font-weight:700;color:var(--primary);border:1.5px solid var(--primary);border-radius:2px;padding:2px 6px;background:var(--fictionBg)}
.fiction-head{display:flex;align-items:center;gap:5px;color:var(--primary);font-size:9px;letter-spacing:.05em;text-transform:uppercase}
.fiction-head b{font-weight:700}
.fiction-note{color:var(--muted);text-transform:none;letter-spacing:0;font-size:9px;margin-left:auto;font-style:italic}
.fiction p{font-family:'Lora',serif;font-style:italic;font-size:13px;line-height:1.5;margin-top:5px;color:var(--ink)}
.feedback{display:flex;align-items:center;gap:5px;margin-top:6px}
.fb{display:inline-flex;align-items:center;gap:4px;font-size:9.5px;color:var(--muted);border:1px solid var(--line);border-radius:20px;padding:3px 8px;background:var(--surface)}
.fb b{font-weight:600}
.fb.active.up{color:var(--onPrimary);background:var(--accent);border-color:var(--accent)}
.fb.active.down{color:var(--onPrimary);background:var(--danger);border-color:var(--danger)}
.fb-hint{font-size:8.5px;color:var(--muted);font-style:italic;margin-left:4px}
.news-card{background:var(--surface);border:1px solid var(--line);border-left:3px solid var(--primary);border-radius:10px;padding:11px 14px 10px;box-shadow:0 2px 0 rgba(120,90,50,.04)}
.news-top{display:flex;align-items:center;gap:8px;font-size:9px;letter-spacing:.05em;color:var(--muted)}
.news-tag{text-transform:uppercase;font-weight:700;letter-spacing:.14em;color:var(--primary);border:1px solid var(--primary);border-radius:2px;padding:1px 4px;font-size:8px}
.src{font-weight:600;color:var(--ink)}
.date{margin-left:auto;font-variant-numeric:tabular-nums}
.news-card h3{font-family:'Lora',serif;font-size:15.5px;line-height:1.3;font-weight:600;margin:6px 0 4px}
.snippet{font-size:11.5px;line-height:1.45;color:var(--muted)}
.news-actions{display:flex;align-items:center;gap:12px;margin-top:9px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:5px;border-radius:8px;font-weight:600;letter-spacing:.01em;border:1px solid transparent;white-space:nowrap}
.btn.sm{font-size:10px;padding:5px 10px}
.btn.solid{background:var(--primary);color:var(--onPrimary);border-color:var(--primary)}
.btn.outline{border-color:var(--line);color:var(--ink);background:var(--surface)}
.btn.outline.danger{color:var(--danger);border-color:var(--danger)}
.btn.ghost{color:var(--muted)}
.btn.full{width:100%;padding:9px 12px;font-size:11.5px;margin-top:4px}
.src-link{font-size:9.5px;color:var(--primary);display:inline-flex;align-items:center;gap:3px;border-bottom:1px solid transparent}
.err-card{display:flex;align-items:center;gap:11px;background:#F9E7E2;border:1px solid #E4BCB2;border-radius:10px;padding:10px 13px;max-width:92%}
body.dark .err-card{background:#3A211C;border-color:#6B3830}
.err-ico{color:var(--danger);flex:none}
.err-copy{flex:1;min-width:0}
.err-copy b{display:block;font-size:11.5px;color:var(--danger)}
.err-copy span{display:block;font-size:9.5px;color:var(--muted);margin-top:1px}
.msg.typing{display:flex;align-items:center;gap:8px}
.typing-ava .mini-ava{width:24px;height:24px}
.typing-pill{display:inline-flex;align-items:center;gap:7px;font-size:9.5px;color:var(--muted);background:var(--surface2);border:1px solid var(--line);border-radius:20px;padding:5px 11px;font-style:italic}
.dots{display:inline-flex;gap:3px}
.dots i{width:4px;height:4px;border-radius:50%;background:var(--primary);opacity:.35;animation:blink 1.2s infinite}
.dots i:nth-child(2){animation-delay:.2s}.dots i:nth-child(3){animation-delay:.4s}
@keyframes blink{0%,60%,100%{opacity:.25}30%{opacity:1}}
.composer{flex:none;display:flex;align-items:center;gap:9px;padding:13px 22px 16px;border-top:1px solid var(--line2);background:var(--surface)}
.round-btn{width:34px;height:34px;border-radius:50%;border:1px solid var(--line);display:grid;place-items:center;color:var(--muted);background:var(--surface)}
.composer .input{flex:1;height:38px;display:flex;align-items:center;padding:0 14px;border:1px solid var(--line);border-radius:10px;background:var(--surface2);font-size:12px;color:var(--muted)}
.send{width:38px;height:38px;border-radius:10px;background:var(--primary);color:var(--onPrimary);display:grid;place-items:center}

/* ---------- right panel ---------- */
.panel{background:var(--surface);border-left:1px solid var(--line);display:flex;flex-direction:column;min-height:0;position:relative}
.panel::after{content:"";position:absolute;left:0;right:0;bottom:0;height:34px;background:linear-gradient(transparent,var(--surface));pointer-events:none;z-index:2}
.tabs{flex:none;display:flex;gap:2px;padding:11px 18px 0;border-bottom:1px solid var(--line);background:var(--surface2)}
.tab{position:relative;font-size:10.5px;font-weight:600;color:var(--muted);padding:8px 9px 10px;letter-spacing:.02em;display:inline-flex;align-items:center;gap:4px}
.tab.active{color:var(--primary)}
.tab.active::after{content:"";position:absolute;left:8px;right:8px;bottom:-1px;height:2px;background:var(--primary);border-radius:2px}
.tab .count{font-size:8px;background:var(--line2);color:var(--muted);border-radius:8px;padding:1px 5px;font-weight:700}
.tab.active .count{background:var(--primary);color:var(--onPrimary)}
.panel-scroll{flex:1;min-height:0;overflow:hidden;padding:17px 20px 20px}
.panel-head{margin-bottom:14px}
.panel-head h2{font-family:'Lora',serif;font-size:23px;font-weight:600;margin-top:2px}
.panel-intro{font-size:10.5px;line-height:1.5;color:var(--muted);margin-top:4px}
.panel-intro.small{font-size:9px;margin-top:7px}
.mem-group{margin-bottom:12px}
.mem-group h4,.stories h4{display:flex;align-items:center;gap:7px;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-bottom:5px}
.mem-group h4 span{font-size:8px;background:var(--line2);border-radius:8px;padding:1px 5px;letter-spacing:0}
.fact{display:flex;align-items:flex-start;gap:8px;padding:7px 0;border-bottom:1px dotted var(--line)}
.fact-copy{flex:1;min-width:0}
.fact-copy p{font-size:11.5px;line-height:1.35}
.fact-copy span{display:block;font-size:8.5px;color:var(--muted);margin-top:2px}
.del{color:var(--muted);opacity:.6;flex:none;width:24px;height:24px;display:grid;place-items:center;border-radius:6px}
.del:hover{opacity:1;color:var(--danger);background:var(--surface2)}
.stories{border-top:1px solid var(--line);padding-top:11px}
.fiction-chip{font-size:7.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--primary);border:1px solid var(--primary);border-radius:2px;padding:1px 4px}
.story{padding:8px 0;border-bottom:1px dotted var(--line)}
.story-date{font-size:8.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--primary);font-weight:600}
.story h5{font-family:'Lora',serif;font-size:12px;line-height:1.3;margin:2px 0 2px;font-weight:600}
.story p{font-size:9.5px;line-height:1.45;color:var(--muted);font-style:italic}
.story-tag{display:inline-flex;align-items:center;gap:3px;font-size:7.5px;color:var(--muted);margin-top:4px;letter-spacing:.08em;text-transform:uppercase}
.news-item{padding:10px 0 11px;border-bottom:1px solid var(--line)}
.news-item:first-child{padding-top:0}
.news-item h4{font-family:'Lora',serif;font-size:13.5px;line-height:1.32;font-weight:600;margin:5px 0 7px}
.news-list .news-actions{margin-top:6px}
.slider-block{padding:9px 0 10px;border-bottom:1px dotted var(--line)}
.shead{display:flex;justify-content:space-between;align-items:baseline}
.slabel{font-size:11.5px;font-weight:600}
.sval{font-size:11px;font-weight:700;color:var(--primary);font-variant-numeric:tabular-nums}
.shint{font-size:8.5px;color:var(--muted);margin-top:1px}
.strack{position:relative;height:4px;border-radius:2px;background:var(--line2);margin:12px 0 5px}
.sband{position:absolute;top:-2px;bottom:-2px;left:var(--lo);right:calc(100% - var(--hi));background:color-mix(in srgb,var(--primary) 13%,transparent);border-radius:3px}
.sfill{position:absolute;left:0;top:0;bottom:0;width:var(--v);background:var(--primary);border-radius:2px;opacity:.85}
.smark{position:absolute;top:-4px;width:1px;height:12px;background:var(--primary);opacity:.55}
.smark.lo{left:var(--lo)}.smark.hi{left:var(--hi)}
.sthum{position:absolute;top:50%;left:var(--v);width:15px;height:15px;transform:translate(-50%,-50%);border-radius:50%;background:var(--surface);border:2px solid var(--primary);box-shadow:0 1px 3px rgba(60,40,20,.25)}
.srange{display:flex;justify-content:space-between;font-size:8px;color:var(--muted);letter-spacing:.05em}
.srange b{color:var(--primary);font-weight:600}
.sends{display:flex;justify-content:space-between;font-size:8px;color:var(--muted);margin-top:2px;font-style:italic}
.changes{margin-top:10px;border-top:1px solid var(--line);padding-top:10px}
.change{display:grid;grid-template-columns:80px 38px minmax(0,1fr);gap:5px;align-items:baseline;padding:5px 0;border-bottom:1px dotted var(--line);font-size:9px}
.ch-param{font-weight:600}
.ch-delta{font-weight:700;color:var(--accent);font-variant-numeric:tabular-nums}
.ch-why{color:var(--muted);line-height:1.35}
.last-adapted{font-size:8.5px;color:var(--muted);margin-top:7px;font-style:italic}
.sum-row{display:flex;align-items:center;gap:8px;justify-content:space-between;padding:9px 0;border-bottom:1px dotted var(--line);font-size:11px}
.sum-row span{color:var(--muted)}
.sum-row b{font-weight:600}
.ok-dot{width:6px;height:6px;border-radius:50%;background:var(--accent)}

/* ---------- modal ---------- */
.scrim{position:absolute;inset:0;background:rgba(30,22,14,.5);backdrop-filter:blur(2px);z-index:20}
.modal{position:absolute;z-index:21;left:50%;top:50%;transform:translate(-50%,-50%);width:800px;max-height:860px;background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:0 30px 90px rgba(20,12,4,.35);display:flex;flex-direction:column;overflow:hidden}
.modal-head{display:flex;justify-content:space-between;align-items:flex-start;padding:20px 24px 14px;border-bottom:1px solid var(--line)}
.modal-head h2{font-family:'Lora',serif;font-size:27px;font-weight:600;margin-top:2px}
.icon-btn{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;color:var(--muted);border:1px solid transparent}
.icon-btn:hover{border-color:var(--line);background:var(--surface2)}
.modal-body{padding:4px 24px 8px;overflow:hidden}
.form-sec{padding:14px 0;border-bottom:1px solid var(--line)}
.form-sec:last-child{border-bottom:0}
.form-sec h3{font-size:12px;font-weight:700;letter-spacing:.01em}
.hint{font-size:9.5px;color:var(--muted);line-height:1.45;margin:2px 0 8px}
label{display:block;font-size:9px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);font-weight:600;margin-top:7px}
input{display:block;width:100%;margin-top:4px;height:34px;border:1px solid var(--line);border-radius:8px;background:var(--surface2);padding:0 10px;font-size:11px;color:var(--ink);letter-spacing:0;font-weight:500;text-transform:none}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.rss-row{display:flex;align-items:center;gap:9px;padding:6px 0;border-bottom:1px dotted var(--line);font-size:10px}
.rss-ico{color:var(--primary)}
.rss-row div{flex:1;min-width:0}
.rss-row b{display:block;font-size:10.5px}
.rss-row span{display:block;font-size:8.5px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rss-add{display:flex;gap:8px;margin-top:9px}
.rss-add input{flex:1;margin:0}
.thr{color:var(--primary);font-size:21px;font-weight:700;letter-spacing:0;text-transform:none;margin-left:6px}
.thr-track{position:relative;height:4px;border-radius:2px;background:var(--line2);margin:10px 0 2px}
.thr-track span{display:block;height:100%;background:var(--primary);border-radius:2px}
.thr-track i{position:absolute;top:50%;left:75%;width:13px;height:13px;transform:translate(-50%,-50%);border-radius:50%;background:var(--surface);border:2px solid var(--primary)}
.modal-foot{display:flex;justify-content:flex-end;gap:8px;padding:14px 24px 18px;border-top:1px solid var(--line);background:var(--surface2)}
.modal-foot .btn{padding:9px 20px;font-size:12px}

/* ---------- phone ---------- */
.phone-board{width:2496px;min-height:1230px;padding:30px 30px 36px;background:
  radial-gradient(800px 420px at 15% -10%,rgba(255,255,255,.5),transparent 60%),var(--board)}
.phone-grid{display:grid;grid-template-columns:repeat(6,390px);gap:18px;padding-top:24px}
.phone{width:390px;height:844px;border-radius:38px;overflow:hidden;background:var(--surface);border:1px solid var(--line);box-shadow:0 28px 60px rgba(50,36,20,.2);position:relative}
.screen{position:absolute;inset:0;display:flex;flex-direction:column;background:var(--surface);color:var(--ink)}
.statusbar{flex:none;height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 24px 0 28px;font-size:11px;font-weight:600;letter-spacing:.02em}
.sb-icons{display:flex;align-items:center;gap:5px;color:var(--ink)}
.p-top{flex:none;height:60px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;border-bottom:1px solid var(--line2)}
.p-person{display:flex;align-items:center;gap:10px;padding-left:6px}
.p-ava{width:38px;height:38px;border-radius:50%;overflow:hidden;border:1px solid var(--fictionLine);display:block;background:var(--surface2)}
.p-ava svg{display:block;width:100%;height:100%}
.p-person b{display:block;font-family:'Lora',serif;font-size:16px;font-weight:600;line-height:1.1}
.p-person span{display:flex;align-items:center;gap:5px;font-size:9.5px;color:var(--muted);margin-top:2px}
.p-actions{display:flex;gap:3px}
.p-title{font-family:'Lora',serif;font-size:17px;font-weight:600}
.p-chat{flex:1;min-height:0;overflow:hidden;padding:10px 14px 4px;display:flex;flex-direction:column;gap:9px;justify-content:flex-end;
  background:repeating-linear-gradient(180deg,transparent 0 27px,rgba(120,100,70,.04) 27px 28px)}
.p-chat{position:relative;z-index:0}
.p-chat.dimmed{opacity:.45;filter:saturate(.7)}
.p-chat .msg.user .bubble{max-width:84%;padding:8px 11px 6px}
.p-chat .msg.user p{font-size:12.5px}
.p-chat .msg.char{max-width:100%;gap:8px}
.p-chat .msg-ava{width:26px}
.p-chat .mini-ava{width:26px;height:26px}
.p-chat .msg-meta b{font-size:12px}
.p-chat .msg.char .body,.p-chat .after{font-size:13px;line-height:1.45}
.p-chat .fiction{padding:8px 10px 8px;margin-top:6px}
.p-chat .fiction p{font-size:11.5px;line-height:1.4}
.p-chat .fiction-note{display:none}
.p-chat .stamp{font-size:6.5px;padding:1px 4px;top:-7px}
.p-chat .feedback{margin-top:4px}
.p-chat .fb{padding:2px 6px;font-size:9px}
.p-chat .fb-hint{display:none}
.p-chat .news-card{padding:9px 11px 8px}
.p-chat .news-card h3{font-size:13px;margin:4px 0 3px}
.p-chat .snippet{font-size:10.5px}
.p-chat .news-tag{font-size:7px}
.p-chat .err-card{padding:8px 10px;gap:8px}
.p-chat .err-copy b{font-size:10.5px}
.p-chat .err-copy span{font-size:8.5px}
.p-chat .typing-pill{font-size:9px;padding:4px 9px}
.p-composer{flex:none;display:flex;align-items:center;gap:7px;padding:8px 12px;border-top:1px solid var(--line2)}
.p-composer .round-btn{width:32px;height:32px}
.p-composer .input{flex:1;height:34px;display:flex;align-items:center;padding:0 12px;border:1px solid var(--line);border-radius:9px;background:var(--surface2);font-size:11px;color:var(--muted)}
.p-composer .send{width:34px;height:34px;border-radius:9px}
.p-tabbar{flex:none;height:60px;display:grid;grid-template-columns:repeat(5,1fr);border-top:1px solid var(--line);background:var(--surface2);padding-bottom:6px}
.p-tab{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:8.5px;color:var(--muted);letter-spacing:.02em}
.p-tab.active{color:var(--primary);font-weight:600}
.p-tab.active .ic{stroke-width:2.1}
.homebar{position:absolute;left:50%;bottom:6px;width:120px;height:4px;border-radius:3px;background:var(--ink);opacity:.28;transform:translateX(-50%);z-index:30}
.p-body{flex:1;min-height:0;overflow:hidden;padding:12px 16px 8px;position:relative;background:var(--surface)}
.p-body::after{content:"";position:absolute;left:0;right:0;bottom:0;height:28px;background:linear-gradient(transparent,var(--surface));pointer-events:none}
.p-pagehead{margin-bottom:10px}
.p-pagehead h2{font-family:'Lora',serif;font-size:22px;font-weight:600}
.p-pagehead p{font-size:10px;color:var(--muted);margin-top:2px;line-height:1.4}
.p-body .mem-group h4{font-size:9px;margin-bottom:3px}
.p-body .fact{padding:6px 0}
.p-body .fact-copy p{font-size:10.5px}
.p-body .fact-copy span{font-size:8px}
.p-body .stories h4{font-size:9px}
.p-body .story h5{font-size:11.5px}
.p-body .story p{font-size:9px}
.p-body .news-item{padding:8px 0}
.p-body .news-item h4{font-size:12.5px;margin:4px 0 5px}
.p-body .news-actions{margin-top:5px}
.p-body .slider-block{padding:6px 0 7px}
.p-body .slabel{font-size:11px}.p-body .shint{font-size:8px}
.p-body .strack{margin:9px 0 4px}
.p-body .changes{margin-top:7px;padding-top:7px}
.p-body .change{font-size:8.5px;padding:4px 0}
.p-body .btn.full{margin-top:6px;padding:8px;font-size:11px}
.p-body .form-sec{padding:9px 0}
.p-body .form-sec h3{font-size:11px}
.p-body .hint{font-size:8.5px}
.p-body label{font-size:8px;margin-top:5px}
.p-body input{height:30px;font-size:10px}
.p-body .rss-row{padding:4px 0;font-size:9px}
.p-body .rss-row b{font-size:9.5px}
.p-body .rss-row span{font-size:7.5px}
.sheet-scrim{position:absolute;inset:0;background:rgba(30,22,14,.42);z-index:20}
.sheet{position:absolute;left:0;right:0;bottom:0;max-height:760px;z-index:21;background:var(--surface);border-top:1px solid var(--line);border-radius:24px 24px 0 0;padding:10px 20px 18px;box-shadow:0 -18px 50px rgba(30,20,10,.3);overflow:hidden}
.grabber{display:block;width:40px;height:4px;border-radius:3px;background:var(--line);margin:0 auto 12px}
.sheet-head{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:9px}
.sheet-person{display:flex;align-items:center;gap:12px}
.sheet-ava{width:58px;height:58px;border-radius:50%;overflow:hidden;border:1px solid var(--fictionLine);display:block}
.sheet-ava svg{display:block;width:100%;height:100%}
.sheet-person h2{font-family:'Lora',serif;font-size:23px;font-weight:600}
.sheet-person p{font-size:10px;color:var(--muted);margin-top:2px}
.sheet-bio{font-size:11px;line-height:1.5;color:var(--muted);margin-bottom:10px}
.sheet .mood-card{margin-bottom:9px}
.sheet .log{margin-bottom:9px}
.sheet .emotions{padding:10px 12px}
"""


def palette_swatches(theme):
    p = LIGHT if theme == "light" else DARK
    keys = [("bg", "bg"), ("surface", "surface"), ("ink", "text"), ("primary", "primary"), ("accent", "accent"), ("fictionBg", "fiction"), ("danger", "danger"), ("line", "line")]
    return "".join(f'<div class="sw"><i style="background:{p[k]}"></i><b>{label}</b><span>{p[k]}</span></div>' for k, label in keys)


def board_head(theme):
    t = "Светлая тема" if theme == "light" else "Тёмная тема"
    return f"""
    <header class="board-head">
      <div class="bh-left">
        <div class="kicker">Вариант 01 · {t}</div>
        <h1>{TITLE}</h1>
        <div class="bh-mood">{MOOD}</div>
        <p class="bh-pitch">{PITCH}</p>
      </div>
      <div class="bh-right">
        <div class="swatches">{palette_swatches(theme)}</div>
        <div class="bh-fonts"><b>Lora</b> — заголовки и реплики Миры · <b>Golos Text</b> — интерфейс<br>{' · '.join(TRAITS)}</div>
      </div>
    </header>"""


def build_desktop(theme):
    body_cls = "board" if theme == "light" else "board dark"
    frames = [("memory", "Чат + Память"), ("news", "Чат + Новости"), ("style", "Чат + Стиль"), ("settings", "Настройки")]
    grid = "".join(
        f'<figure><figcaption><b>{i + 1:02d}</b>{label}<span class="cap-theme">{"светлая" if theme == "light" else "тёмная"}</span></figcaption>{desktop_app(tab)}</figure>'
        for i, (tab, label) in enumerate(frames)
    )
    html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=2810"><title>Вариант 1 · Дневник · {theme}</title>
<style>
@import url("../_assets/fonts.css");
body{{{vars(theme)}}}
{CSS}
</style></head><body class="{body_cls}">{board_head(theme)}<div class="grid">{grid}</div></body></html>"""
    return html


def build_phone(theme):
    body_cls = "phone-board" if theme == "light" else "phone-board dark"
    cards = "".join(
        f'<figure><figcaption><b>{label.split(" · ")[0]}</b>{label.split(" · ")[1]}<span class="cap-theme">{"светлая" if theme == "light" else "тёмная"}</span></figcaption><div class="phone">{fn()}</div></figure>'
        for label, fn in PHONE_FRAMES
    )
    html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=2496"><title>Вариант 1 · Дневник · телефон · {theme}</title>
<style>
@import url("../_assets/fonts.css");
body{{{vars(theme)}}}
{CSS}
</style></head><body class="{body_cls}">{board_head(theme).replace('Вариант 01', 'Вариант 01 · телефон')}<div class="phone-grid">{cards}</div></body></html>"""
    return html


def main():
    for theme in ("light", "dark"):
        h = build_desktop(theme)
        html_path = ROOT / NAME / f"desktop-{theme}.html"
        write(html_path, h)
        shoot(html_path, ROOT / NAME / f"desktop-{theme}.png", 2810, 2460)
        h = build_phone(theme)
        html_path = ROOT / NAME / f"phone-{theme}.html"
        write(html_path, h)
        shoot(html_path, ROOT / NAME / f"phone-{theme}.png", 2496, 1230)


if __name__ == "__main__":
    main()
