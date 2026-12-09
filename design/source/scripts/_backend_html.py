"""IR -> absolutely positioned HTML (self-contained, inline CSS). Optional Google Fonts link with system fallbacks."""

import html, json
from urllib.parse import quote
from _model import font_css, DEFAULT_CONTENT


def _col(c):
    return c


def _fill(f):
    if f is None:
        return "transparent"
    if isinstance(f, dict):
        return f"linear-gradient(to bottom, {f['stops'][0]}, {f['stops'][-1]})"
    return f


def _px(v):
    return f"{round(v, 2)}px"


def node_html(n, t=None, _inherit=None):
    """t: Theme used for font families (needed for text nodes); passed down."""
    p = n.p
    base = f"left:{_px(n.x)};top:{_px(n.y)};width:{_px(n.w)};height:{_px(n.h)};"
    if n.kind in ("frame", "rect", "ellipse"):
        st = base + "background:" + _fill(p.get("fill")) + ";"
        if n.kind == "ellipse":
            st += "border-radius:50%;"
        elif p.get("radius"):
            st += f"border-radius:{_px(p['radius'])};"
        if p.get("stroke"):
            st += f"border:{p['sw']}px solid {p['stroke']};"
        if p.get("shadow"):
            c, y, b = p["shadow"]
            st += f"box-shadow:0 {y}px {b}px {c};"
        if p.get("clip"):
            st += "overflow:hidden;"
        if p.get("opacity", 1) != 1:
            st += f"opacity:{p['opacity']};"
        inner = "".join(node_html(k, t) for k in n.kids)
        return f'<div class="n" data-name="{html.escape(p.get("name", ""))}" style="{st}">{inner}</div>'
    if n.kind == "text":
        th = p.get("theme") or t
        fam = font_css(th, p["font"]) if th else "system-ui"
        st = (
            base.replace(f"height:{_px(n.h)};", "")
            + f"font-family:{fam};font-weight:{p['weight']};font-size:{p['size']}px;line-height:{p['lh']}px;color:{p['color']};text-align:{p['align']};"
        )
        if p["ls"]:
            st += f"letter-spacing:{p['ls']}px;"
        if p.get("upper"):
            st += "text-transform:uppercase;"
        if p.get("opacity", 1) != 1:
            st += f"opacity:{p['opacity']};"
        if p["autow"]:
            st += "white-space:nowrap;width:auto;"
        elif p["wrap"]:
            st += f"height:{_px(n.h)};overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:{p['lines']};"
        else:
            st += f"height:{_px(n.h)};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"
        return f'<div class="n t" style="{st}">{html.escape(p["s"])}</div>'
    if n.kind == "icon":
        from _ir import ICONS

        spec = ICONS[p["icon"]]
        col = p["color"]
        sw = p["sw"] * (1.5 if spec.get("thick") else 1)
        body = "".join(f'<path d="{d}"/>' for d in spec.get("p", [])) + "".join(
            f'<circle cx="{cx}" cy="{cy}" r="{r}"/>' for cx, cy, r in spec.get("c", [])
        )
        return f'<svg class="n" style="{base}" viewBox="0 0 24 24" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    raise ValueError(n.kind)


def render(n, t):
    """Root node placed at 0,0 with explicit size."""
    return node_html(n, t)


def fonts_link(specs, offline=False):
    """specs: list of google font specs like 'Onest:wght@400;600'."""
    specs = [s for s in specs if s]
    if offline or not specs:
        return ""
    q = "&".join("family=" + quote(s, safe=":@;+,") for s in dict.fromkeys(specs))
    return (
        f'<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&display=swap">'
    )


BASE_CSS = """
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{background:#ECEAE5;color:#1d1d1b;font:15px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.n{position:absolute;margin:0}.t{margin:0;padding:0}
.stage{position:relative;transform-origin:0 0}
.wrap{padding:28px 24px 60px;max-width:100%}
h1.page{font-size:34px;line-height:1.15;margin:0 0 6px;letter-spacing:-.02em}
.lead{color:#55554f;margin:0 0 22px;max-width:980px}
.cards{display:flex;gap:18px;flex-wrap:wrap;margin-bottom:36px}
.card{flex:1 1 360px;max-width:560px;background:#fff;border-radius:20px;padding:18px 20px;box-shadow:0 1px 3px #0001,0 8px 24px #0000000d;text-decoration:none;color:inherit;display:block}
.card h2{margin:0 0 2px;font-size:22px}.card .mood{color:#6b6b64;font-size:14px;margin-bottom:12px}
.strip{display:flex;height:26px;border-radius:8px;overflow:hidden;margin:4px 0}
.strip i{flex:1}.thumbs{display:flex;gap:14px;margin-top:12px;justify-content:center}
.thumb{position:relative;overflow:hidden;border-radius:20px}
.pick{background:#1d1d1b;color:#fff;border-radius:14px;padding:12px 16px;margin:0 0 28px;max-width:980px;font-size:14px}
nav.tabs{position:sticky;top:0;z-index:5;background:#ECEAE5ee;backdrop-filter:blur(6px);padding:10px 24px;display:flex;gap:14px;border-bottom:1px solid #0001}
nav.tabs a{color:#1d1d1b;text-decoration:none;font-weight:600;font-size:14px;padding:6px 12px;border-radius:999px;background:#fff}
section.board{margin:0 0 70px}
"""

FIT_JS = """<script>
(function(){function fit(){document.querySelectorAll('.fitbox').forEach(function(b){var s=b.firstElementChild,w=+b.dataset.w,h=+b.dataset.h,k=Math.min(1,(b.parentElement.clientWidth)/w);s.style.transform='scale('+k+')';b.style.width=(w*k)+'px';b.style.height=(h*k)+'px';});}
addEventListener('resize',fit);addEventListener('load',fit);fit();})();</script>"""


def fitbox(node, t, scale=1.0):
    return (
        f'<div class="fitbox" data-w="{node.w}" data-h="{node.h}"><div class="stage" style="width:{node.w}px;height:{node.h}px">'
        f"{node_html(node, t)}</div></div>"
    )


def scaled(node, t, k):
    return (
        f'<div class="thumb" style="width:{node.w * k}px;height:{node.h * k}px"><div style="position:absolute;left:0;top:0;width:{node.w}px;height:{node.h}px;transform:scale({k});transform-origin:0 0">'
        f"{node_html(node, t)}</div></div>"
    )


def page(title, body, fonts="", extra_css="", lang="en"):
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title>{fonts}<style>{BASE_CSS}{extra_css}</style></head><body>{body}{FIT_JS}"
        f'<script>addEventListener("load",function(){{setTimeout(function(){{var h=Math.max(document.body.scrollHeight,document.documentElement.scrollHeight);var m=document.createElement("meta");m.name="page-height";m.content=h;document.head.appendChild(m)}},900)}});</script></body></html>'
    )
