#!/usr/bin/env python3
"""Builds the SVG plates used by the profile README.

GitHub shows README images with scripts and font loading switched off, so all
text here is drawn as glyph outlines and every animation is plain CSS inside
the SVG. Each plate is built twice: a wide one for desktop and a tall one for
phones; the README picks between them with a <picture> element.

Run from the repo root:

    uv run --with fonttools --with brotli --with uharfbuzz tools/build.py
"""
import datetime as dt
import io
import json
import random
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
OUT = ROOT / "assets"

# The palette of endritbasha.com.
LACQUER, DEEP, FELT = "#0b1d18", "#071310", "#10271f"
BRASS, GILT, BONE = "#c8a56a", "#ebd29f", "#eee7d8"
SAGE, MOSS, OK = "#a9b3a8", "#7f8f85", "#8fd1b0"


def n(v):
    """A short number for SVG attributes."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


class Face:
    """One static instance of a variable font, shaped with HarfBuzz."""

    def __init__(self, key, filename, **axes):
        font = TTFont(FONTS / filename)
        inst = instancer.instantiateVariableFont(font, axes, inplace=False)
        inst.flavor = None
        buf = io.BytesIO()
        inst.save(buf)
        data = buf.getvalue()
        self.key = key
        self.tt = TTFont(io.BytesIO(data))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphset = self.tt.getGlyphSet()
        self.hb = hb.Font(hb.Face(data))
        self._paths = {}

    def path(self, gid):
        if gid not in self._paths:
            pen = SVGPathPen(self.glyphset, ntos=lambda v: str(int(round(v))))
            self.glyphset[self.tt.getGlyphName(gid)].draw(pen)
            self._paths[gid] = pen.getCommands()
        return self._paths[gid]

    def shape(self, text, tracking=0.0):
        """Returns ([(glyph id, x, y)], advance) in font units."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        extra = tracking * self.upem
        run, x = [], 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            run.append((info.codepoint, x + pos.x_offset, pos.y_offset))
            x += pos.x_advance + extra
        return run, max(0.0, x - extra)

    def width(self, text, size, tracking=0.0):
        return self.shape(text, tracking)[1] * size / self.upem

    def wrap(self, text, size, max_width):
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and self.width(trial, size) > max_width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        return lines


BODONI = "bodoni-moda-latin-opsz-normal.woff2"
HANKEN = "hanken-grotesk-latin-wght-normal.woff2"
D_HERO = Face("a", BODONI, wght=400, opsz=96)   # the name
D_HEAD = Face("b", BODONI, wght=480, opsz=28)   # plate titles
D_NUM = Face("c", BODONI, wght=500, opsz=24)    # numerals
S_BODY = Face("d", HANKEN, wght=400)
S_MED = Face("e", HANKEN, wght=560)


class Doc:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.glyphs, self.defs, self.css, self.body = {}, [], [], []

    def text(self, face, s, x, y, size, fill, anchor="start", tracking=0.0, attrs=""):
        run, adv = face.shape(s, tracking)
        k = size / face.upem
        width = adv * k
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        uses = []
        for gid, gx, gy in run:
            d = face.path(gid)
            if not d:
                continue
            gid_ = f"{face.key}{gid}"
            self.glyphs[gid_] = d
            uses.append(f'<use href="#{gid_}" x="{n(gx)}"' + (f' y="{n(gy)}"' if gy else "") + "/>")
        return (
            f'<g transform="translate({n(x)} {n(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}"{attrs}>'
            + "".join(uses)
            + "</g>"
        )

    def add(self, *parts):
        self.body.extend(parts)

    def render(self):
        w, h = self.w, self.h
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        css = "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t d"><title id="t">{self.title}</title><desc id="d">{self.desc}</desc>'
            f"<style>{css}</style><defs>"
            f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{LACQUER}"/>'
            f'<stop offset="1" stop-color="{DEEP}"/></linearGradient>'
            f'<clipPath id="clip"><rect width="{w}" height="{h}" rx="16"/></clipPath>'
            + "".join(self.defs)
            + glyphs
            + f'</defs><g clip-path="url(#clip)"><rect width="{w}" height="{h}" fill="url(#bg)"/>'
            + "".join(self.body)
            + "</g>"
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="{BRASS}" stroke-opacity=".28"/>'
            "</svg>"
        )


def num(doc, value, x, y, size, anchor="start"):
    """A numeral in the display face. A trailing plus is set in the sans face, which survives small sizes."""
    plus = value.endswith("+")
    core = value[:-1] if plus else value
    cw = D_NUM.width(core, size)
    pw = S_BODY.width("+", size * .7) + size * .04 if plus else 0
    if anchor == "middle":
        x -= (cw + pw) / 2
    elif anchor == "end":
        x -= cw + pw
    out = doc.text(D_NUM, core, x, y, size, GILT)
    if plus:
        out += doc.text(S_BODY, "+", x + cw + size * .04, y - size * .16, size * .7, GILT)
    return out


def kicker(doc, s, x, y, size=11.5):
    return doc.text(S_MED, s.upper(), x, y, size, BRASS, tracking=0.14)


def arrow(x, y, color, size=5.0):
    """A small right arrow whose shaft ends at (x, y)."""
    return (
        f'<path d="M{n(x - 16)} {n(y)}H{n(x)}M{n(x - size)} {n(y - size)}L{n(x)} {n(y)}L{n(x - size)} {n(y + size)}" '
        f'fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------

def loom(doc, w, h, node, rnd, count=34, y_in=None, y_out=None):
    """Threads that run in from the left, meet at one point and fan out again."""
    nx, ny = node
    y_in = y_in or (-30, h + 30)
    y_out = y_out or (-40, h + 40)
    doc.defs.append(
        f'<radialGradient id="glow"><stop offset="0" stop-color="{GILT}" stop-opacity=".55"/>'
        f'<stop offset=".25" stop-color="{BRASS}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></radialGradient>'
    )
    doc.css.append(
        "@keyframes flow{to{stroke-dashoffset:-240}}"
        "@keyframes breathe{0%,100%{opacity:.55}50%{opacity:1}}"
        ".f{animation:flow linear infinite}.glow{animation:breathe 5s ease-in-out infinite}"
    )
    threads, sparks = [], []
    for i in range(count):
        t = i / (count - 1)
        y0 = y_in[0] + (y_in[1] - y_in[0]) * t + rnd.uniform(-6, 6)
        y1 = y_out[0] + (y_out[1] - y_out[0]) * (1 - t) + rnd.uniform(-8, 8)
        d = (
            f"M-10 {n(y0)}C{n(nx * .45)} {n(y0)} {n(nx * .72)} {n(ny)} {n(nx)} {n(ny)}"
            f"S{n(nx + (w - nx) * .55)} {n(y1)} {n(w + 10)} {n(y1)}"
        )
        op = rnd.uniform(.10, .34)
        threads.append(f'<path d="{d}" stroke-opacity="{n(op)}"/>')
        if i % 3 == 0:
            dur = rnd.uniform(7, 13)
            sparks.append(
                f'<path class="f" d="{d}" stroke-dasharray="2 238" '
                f'style="animation-duration:{n(dur)}s;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    return (
        f'<g fill="none" stroke="{BRASS}" stroke-width=".7">{"".join(threads)}</g>'
        f'<g fill="none" stroke="{GILT}" stroke-width="2" stroke-linecap="round">{"".join(sparks)}</g>'
        f'<circle class="glow" cx="{n(nx)}" cy="{n(ny)}" r="{n(min(w, h) * .42)}" fill="url(#glow)"/>'
        f'<circle cx="{n(nx)}" cy="{n(ny)}" r="2.6" fill="{GILT}"/>'
    )


HERO_LINE_A = "Software engineer at GEICO."
HERO_LINE_B = "I love building software that solves real problems."


def hero(mobile):
    rnd = random.Random(7)
    title = "Endrit Basha"
    desc = f"{HERO_LINE_A} {HERO_LINE_B}"
    if not mobile:
        doc = Doc(880, 340, title, desc)
        doc.add(loom(doc, 880, 340, (628, 150), rnd))
        doc.add(doc.text(D_HERO, "Endrit", 40, 128, 112, BONE))
        doc.add(doc.text(D_HERO, "Basha", 40, 232, 112, BONE))
        w = S_MED.width(HERO_LINE_A + " ", 17.5)
        doc.add(doc.text(S_MED, HERO_LINE_A, 44, 292, 17.5, BONE))
        doc.add(doc.text(S_BODY, HERO_LINE_B, 44 + w, 292, 17.5, SAGE))
    else:
        doc = Doc(440, 440, title, desc)
        doc.add(loom(doc, 440, 440, (318, 372), rnd, count=26, y_in=(326, 452), y_out=(312, 456)))
        doc.add(doc.text(D_HERO, "Endrit", 22, 112, 104, BONE))
        doc.add(doc.text(D_HERO, "Basha", 22, 208, 104, BONE))
        doc.add(doc.text(S_MED, HERO_LINE_A, 26, 252, 18, BONE))
        for i, line in enumerate(S_BODY.wrap(HERO_LINE_B, 18, 380)):
            doc.add(doc.text(S_BODY, line, 26, 278 + i * 25, 18, SAGE))
    return doc


# --------------------------------------------------------------------------
# The last 12 months
# --------------------------------------------------------------------------

LEVELS = {
    "NONE": "#12281f",
    "FIRST_QUARTILE": "#3d4330",
    "SECOND_QUARTILE": "#6d6443",
    "THIRD_QUARTILE": "#a58c5a",
    "FOURTH_QUARTILE": GILT,
}


def load_year():
    raw = json.loads((ROOT / "tools" / "contributions.json").read_text())
    col = raw["data"]["user"]["contributionsCollection"]
    cal = col["contributionCalendar"]
    total, private = cal["totalContributions"], col["restrictedContributionsCount"]
    return cal["weeks"], total, private


def heat(doc, weeks, x0, y0, pitch, cell):
    gw = len(weeks) * pitch
    doc.css.append(
        f"@keyframes sweep{{0%{{transform:translateX({n(-gw * .14)}px)}}60%,100%{{transform:translateX({n(gw)}px)}}}}"
        ".sweep{animation:sweep 9s ease-in-out infinite}"
    )
    doc.defs.append(
        f'<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{GILT}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{GILT}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{GILT}" stop-opacity="0"/></linearGradient>'
    )
    out, months, last_month = [], [], None
    for i, week in enumerate(weeks):
        cells = []
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            row = (date.weekday() + 1) % 7  # Sunday first, as on GitHub
            cells.append(
                f'<rect x="{n(x0 + i * pitch)}" y="{n(y0 + row * pitch)}" width="{n(cell)}" height="{n(cell)}" '
                f'rx="{n(cell * .22)}" fill="{LEVELS[day["contributionLevel"]]}"/>'
            )
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and i < len(weeks) - 2:
            if last_month is not None or first.day <= 7:
                months.append((i, first.strftime("%b")))
            last_month = first.month
        out.append("".join(cells))
    doc.defs.append(
        f'<clipPath id="grid"><rect x="{n(x0)}" y="{n(y0 - 4)}" width="{n(gw)}" height="{n(7 * pitch + 6)}"/></clipPath>'
    )
    out.append(
        f'<g clip-path="url(#grid)"><rect class="sweep" x="{n(x0)}" y="{n(y0 - 4)}" width="{n(gw * .14)}" '
        f'height="{n(7 * pitch + 6)}" fill="url(#beam)"/></g>'
    )
    return "".join(out), months


def year(mobile):
    weeks, total, private = load_year()
    share = round(100 * private / total)
    headline = "Most of what I build is private."
    sub = "So the repositories on this page show very little of it. This is the activity behind them."
    stats = [
        (f"{total // 100 * 100:,}+", "contributions in the last year"),
        (f"{share}%", "of them in private repositories"),
        ("2", "products designed, built and launched"),
        ("8,000+", "automated tests guarding them"),
    ]
    desc = f"{headline} More than {total // 100 * 100:,} contributions in the last year, {share}% of them in private repositories."
    if not mobile:
        doc = Doc(880, 404, "The last 12 months", desc)
        doc.add(kicker(doc, "The last 12 months", 44, 52))
        doc.add(doc.text(D_HEAD, headline, 44, 98, 36, BONE))
        doc.add(doc.text(S_BODY, sub, 44, 128, 15.5, SAGE))
        pitch = (880 - 88) / len(weeks)
        grid, months = heat(doc, weeks, 44, 160, pitch, pitch - 3.2)
        doc.add(grid)
        for i, name in months:
            doc.add(doc.text(S_BODY, name, 44 + i * pitch, 160 + 7 * pitch + 14, 10.5, MOSS))
        colw = (880 - 88) / 4
        for i, (value, label) in enumerate(stats):
            x = 44 + i * colw
            doc.add(num(doc, value, x, 338, 32))
            for j, line in enumerate(S_BODY.wrap(label, 12.8, colw - 34)):
                doc.add(doc.text(S_BODY, line, x, 359 + j * 16.5, 12.8, MOSS))
    else:
        doc = Doc(440, 516, "The last 12 months", desc)
        doc.add(kicker(doc, "The last 12 months", 24, 46))
        for i, line in enumerate(D_HEAD.wrap(headline, 34, 392)):
            doc.add(doc.text(D_HEAD, line, 24, 92 + i * 38, 34, BONE))
        y = 164
        for i, line in enumerate(S_BODY.wrap(sub, 16.5, 392)):
            doc.add(doc.text(S_BODY, line, 24, y + i * 24, 16.5, SAGE))
        pitch = (440 - 48) / len(weeks)
        grid, months = heat(doc, weeks, 24, 248, pitch, pitch - 1.6)
        doc.add(grid)
        for i, name in months[::2]:
            doc.add(doc.text(S_BODY, name, 24 + i * pitch, 248 + 7 * pitch + 15, 11, MOSS))
        for i, (value, label) in enumerate(stats):
            x = 24 + (i % 2) * 200
            y = 378 + (i // 2) * 74
            doc.add(num(doc, value, x, y, 34))
            for j, line in enumerate(S_BODY.wrap(label, 13, 176)):
                doc.add(doc.text(S_BODY, line, x, y + 20 + j * 16, 13, MOSS))
    return doc


# --------------------------------------------------------------------------
# Visualisations for the work plates. Each draws into a (w, h) panel at 0,0.
# --------------------------------------------------------------------------

def vis_oneams(doc, w, h):
    """An approval inbox: the assistant drafts, a person approves."""
    pad, y = 22, 36
    steps = ["Ask", "Draft", "Approve", "Done"]
    xs = [pad + 16 + i * (w - 2 * pad - 32) / 3 for i in range(4)]
    d = xs[1] - xs[0]
    doc.css.append(
        f"@keyframes walk{{0%,8%{{transform:translateX(0)}}22%,34%{{transform:translateX({n(d)}px)}}"
        f"48%,64%{{transform:translateX({n(2 * d)}px)}}78%,94%{{transform:translateX({n(3 * d)}px);opacity:1}}"
        f"100%{{transform:translateX({n(3 * d)}px);opacity:0}}}}"
        ".walk{animation:walk 9s ease-in-out infinite}"
        "@keyframes need{0%,46%{opacity:1}52%,100%{opacity:0}}"
        "@keyframes done{0%,46%{opacity:0}52%,100%{opacity:1}}"
        ".need{opacity:0;animation:need 9s linear infinite}.done{animation:done 9s linear infinite}"
    )
    out = [f'<line x1="{n(xs[0])}" y1="{y}" x2="{n(xs[-1])}" y2="{y}" stroke="{BRASS}" stroke-opacity=".4"/>']
    for x, label in zip(xs, steps):
        out.append(f'<circle cx="{n(x)}" cy="{y}" r="3.5" fill="{FELT}" stroke="{BRASS}"/>')
        out.append(doc.text(S_BODY, label, x, y + 22, 12, SAGE, anchor="middle"))
    out.append(f'<circle class="walk" cx="{n(xs[0])}" cy="{y}" r="5" fill="{GILT}"/>')
    cards = ["Renewal reminder · 42 members", "Report · members by level", "Welcome email · 6 new members"]
    top, gap = 78, 9
    ch = (h - top - pad + 4 - 2 * gap) / 3
    pw = 104
    for i, label in enumerate(cards):
        cy = top + i * (ch + gap)
        px, py = w - pad - 12 - pw, cy + ch / 2 - 11
        delay = f' style="animation-delay:{n(i * 1.1)}s"'
        out.append(
            f'<rect x="{pad}" y="{n(cy)}" width="{w - 2 * pad}" height="{n(ch)}" rx="9" fill="{LACQUER}" '
            f'stroke="{BRASS}" stroke-opacity=".22"/>'
        )
        size = 12.5
        while S_BODY.width(label, size) > px - pad - 26:
            size -= .25
        out.append(doc.text(S_BODY, label, pad + 14, cy + ch / 2 + 4.3, size, BONE))
        out.append(
            f'<g class="need"{delay}><rect x="{n(px)}" y="{n(py)}" width="{pw}" height="22" rx="11" fill="none" '
            f'stroke="{BRASS}" stroke-opacity=".8"/>'
            + doc.text(S_MED, "Needs approval", px + pw / 2, py + 15, 10.5, BRASS, anchor="middle")
            + "</g>"
        )
        out.append(
            f'<g class="done"{delay}><rect x="{n(px)}" y="{n(py)}" width="{pw}" height="22" rx="11" fill="{OK}" '
            f'fill-opacity=".14" stroke="{OK}" stroke-opacity=".8"/>'
            + doc.text(S_MED, "Approved", px + pw / 2, py + 15, 10.5, OK, anchor="middle")
            + "</g>"
        )
    return "".join(out)


def vis_aip(doc, w, h):
    """A funnel of records narrowing into a few dated signals."""
    rnd = random.Random(11)
    cy = h * .40
    x0, x1 = 18, w - 18
    g1, g2 = w * .40, w * .72

    def half(x):
        t = (x - x0) / (x1 - x0)
        return h * .30 + (h * .075 - h * .30) * t

    doc.css.append(
        "@keyframes tw{0%,100%{opacity:.25}50%{opacity:.9}}"
        ".tw{animation:tw 4s ease-in-out infinite}"
        "@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(4.2);opacity:0}}"
        ".ping{transform-box:fill-box;transform-origin:center;animation:ping 3s ease-out infinite}"
        f"@keyframes ta{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}"
        f"88%{{opacity:1}}100%{{transform:translateX({n(g1 - x0 - 6)}px);opacity:0}}}}"
        f"@keyframes tb{{0%{{transform:translateX(0);opacity:0}}6%{{opacity:1}}"
        f"92%{{opacity:1}}100%{{transform:translateX({n(g2 - x0 - 6)}px);opacity:0}}}}"
        f"@keyframes tc{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:1}}"
        f"94%{{opacity:1}}100%{{transform:translateX({n(x1 - x0 - 10)}px);opacity:0}}}}"
    )
    out = [
        f'<path d="M{x0} {n(cy - half(x0))}L{n(x1)} {n(cy - half(x1))}M{x0} {n(cy + half(x0))}L{n(x1)} {n(cy + half(x1))}" '
        f'stroke="{BRASS}" stroke-opacity=".35" fill="none"/>'
    ]
    for g in (g1, g2):
        out.append(
            f'<line x1="{n(g)}" y1="{n(cy - half(g) - 8)}" x2="{n(g)}" y2="{n(cy + half(g) + 8)}" '
            f'stroke="{BRASS}" stroke-opacity=".6" stroke-dasharray="2 4"/>'
        )

    def field(count, xa, xb, r, color, op):
        dots = []
        for _ in range(count):
            x = rnd.uniform(xa, xb)
            y = cy + rnd.uniform(-1, 1) * (half(x) - 5)
            cls = ' class="tw" style="animation-delay:-%ss"' % n(rnd.uniform(0, 4)) if rnd.random() < .3 else ""
            dots.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(rnd.uniform(*r))}" fill-opacity="{op}"{cls}/>')
        return f'<g fill="{color}">{"".join(dots)}</g>'

    out.append(field(170, x0 + 6, g1 - 7, (.9, 1.5), MOSS, ".6"))
    out.append(field(44, g1 + 8, g2 - 8, (1.3, 1.8), BRASS, ".85"))
    for i in range(6):
        x = g2 + 14 + i * (x1 - g2 - 30) / 5
        y = cy + rnd.uniform(-1, 1) * (half(x) - 7)
        out.append(f'<circle class="ping" cx="{n(x)}" cy="{n(y)}" r="2.6" fill="none" stroke="{GILT}" '
                   f'style="animation-delay:-{n(rnd.uniform(0, 3))}s"/>')
        out.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="2.6" fill="{GILT}"/>')
    for kind, count in (("ta", 6), ("tb", 3), ("tc", 2)):
        dur = {"ta": 4.0, "tb": 6.0, "tc": 8.0}[kind]
        for _ in range(count):
            y = cy + rnd.uniform(-1, 1) * (half(x1) - 4)
            out.append(
                f'<circle cx="{x0 + 4}" cy="{n(y)}" r="1.9" fill="{GILT}" '
                f'style="animation:{kind} {dur}s linear infinite;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    labels = [
        ((x0 + g1) / 2, "middle", "1.9M", "IRS records screened"),
        ((g1 + g2) / 2, "middle", "127K", "associations"),
        (x1, "end", "Signals", "dated, with evidence"),
    ]
    for x, anchor, value, label in labels:
        out.append(doc.text(D_NUM, value, x, h - 42, 23, GILT, anchor=anchor))
        out.append(doc.text(S_BODY, label, x, h - 23, 10.8, MOSS, anchor=anchor))
    return "".join(out)


def vis_funnels(doc, w, h):
    """A sign-up funnel, with the engineering that sits under each stage."""
    stages = [
        ("Visit", "attribution without cookies"),
        ("Sign up", "abuse limits, double opt-in"),
        ("Trial", "lifecycle email on a schedule"),
        ("Customer", "checkout, tested end to end"),
    ]
    top, bottom, gap = 22, h - 22, 7
    lh = (bottom - top - 3 * gap) / 4
    fx, tw = w * .26, w * .46
    widths = [1.0, .85, .70, .56, .44]
    note_x = fx + tw / 2 + 22
    doc.css.append(
        "@keyframes lit{0%,100%{fill-opacity:var(--o)}12%{fill-opacity:.7}30%{fill-opacity:var(--o)}}"
        ".lit{animation:lit 5.2s ease-in-out infinite}"
        f"@keyframes drop{{0%{{transform:translateY(0);opacity:0}}6%{{opacity:1}}90%{{opacity:1}}"
        f"100%{{transform:translateY({n(bottom - top)}px);opacity:0}}}}"
        ".drop{animation:drop 5.2s linear infinite}"
    )
    out = []
    for i, (name, note) in enumerate(stages):
        y = top + i * (lh + gap)
        a, b = widths[i] * tw / 2, widths[i + 1] * tw / 2
        op = .18 + i * .09
        out.append(
            f'<path class="lit" d="M{n(fx - a)} {n(y)}H{n(fx + a)}L{n(fx + b)} {n(y + lh)}H{n(fx - b)}Z" '
            f'fill="{BRASS}" fill-opacity="{n(op)}" stroke="{BRASS}" stroke-opacity=".55" '
            f'style="--o:{n(op)};animation-delay:{n(i * 1.15)}s"/>'
        )
        out.append(doc.text(S_MED, name, fx, y + lh / 2 + 4.4, 12.5, BONE, anchor="middle"))
        mid = y + lh / 2
        edge = fx + (a + b) / 2
        out.append(
            f'<path d="M{n(edge + 4)} {n(mid)}H{n(note_x - 8)}" stroke="{BRASS}" stroke-opacity=".4" stroke-dasharray="1.5 3"/>'
        )
        lines = S_BODY.wrap(note, 11.2, w - note_x - 12)
        for j, line in enumerate(lines):
            out.append(doc.text(S_BODY, line, note_x, mid + 4 - (len(lines) - 1) * 7 + j * 14, 11.2, SAGE))
    out.append(f'<circle class="drop" cx="{n(fx)}" cy="{top}" r="3" fill="{GILT}"/>')
    return "".join(out)


def vis_ship(doc, w, h):
    """Parallel worktrees merging through one gate into production."""
    cy = h * .45
    mx, x_end = w * .44, w - 30
    steps = ["rebase", "check", "migrate", "push", "verify"]
    loop = 7.0
    dist = n(x_end - mx)
    doc.css.append(
        "@keyframes lane{to{stroke-dashoffset:-34}}.lane{animation:lane 1.5s linear infinite}"
        f"@keyframes pass{{0%,100%{{fill:{FELT}}}6%,30%{{fill:{GILT}}}}}"
        f".pass{{animation:pass {n(loop)}s linear infinite}}"
        "@keyframes chip{0%,100%{opacity:.45}6%,30%{opacity:1}}"
        f".chip{{opacity:.45;animation:chip {n(loop)}s linear infinite}}"
        "@keyframes live{0%,70%{transform:scale(1);opacity:0}74%{opacity:.9}100%{transform:scale(3.4);opacity:0}}"
        f".live{{transform-box:fill-box;transform-origin:center;animation:live {n(loop)}s ease-out infinite}}"
        f"@keyframes run{{0%{{transform:translateX(0);opacity:0}}3%{{opacity:1}}"
        f"72%{{transform:translateX({dist}px);opacity:1}}78%,100%{{transform:translateX({dist}px);opacity:0}}}}"
        f".run{{animation:run {n(loop)}s linear infinite}}"
    )
    out = [doc.text(S_BODY, "4 agents, 4 worktrees", 20, 26, 11.2, MOSS)]
    for i in range(4):
        y = cy + (i - 1.5) * 33
        d = f"M22 {n(y)}H{n(mx - 62)}C{n(mx - 30)} {n(y)} {n(mx - 34)} {n(cy)} {n(mx)} {n(cy)}"
        out.append(f'<path d="{d}" fill="none" stroke="{BRASS}" stroke-opacity=".45" stroke-width="1.1"/>')
        out.append(
            f'<path class="lane" d="{d}" fill="none" stroke="{GILT}" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-dasharray="3 31" style="animation-delay:-{n(i * .37)}s"/>'
        )
        out.append(f'<rect x="17" y="{n(y - 3.5)}" width="7" height="7" rx="1.5" fill="{GILT}"/>')
    out.append(f'<path d="M{n(mx)} {n(cy)}H{n(x_end)}" stroke="{BRASS}" stroke-opacity=".7" stroke-width="1.2"/>')
    span = x_end - mx - 44
    chip_gap = 6
    cw = (w - 40 - 4 * chip_gap) / 5
    chip_y = h - 52
    for i, name in enumerate(steps):
        x = mx + 22 + i * span / 4
        delay = f"animation-delay:{n(.6 + i * .9)}s"
        out.append(f'<circle class="pass" cx="{n(x)}" cy="{n(cy)}" r="5.5" fill="{FELT}" stroke="{BRASS}" style="{delay}"/>')
        cx = 20 + i * (cw + chip_gap)
        out.append(
            f'<g class="chip" style="{delay}"><rect x="{n(cx)}" y="{n(chip_y)}" width="{n(cw)}" height="26" rx="13" '
            f'fill="{LACQUER}" stroke="{BRASS}" stroke-opacity=".5"/>'
            + doc.text(S_MED, name, cx + cw / 2, chip_y + 17, 11, GILT, anchor="middle")
            + "</g>"
        )
    out.append(f'<circle class="live" cx="{n(x_end)}" cy="{n(cy)}" r="5" fill="none" stroke="{OK}"/>')
    out.append(f'<circle cx="{n(x_end)}" cy="{n(cy)}" r="5" fill="{OK}"/>')
    out.append(doc.text(S_MED, "live", x_end, cy - 14, 11, OK, anchor="middle"))
    out.append(f'<circle class="run" cx="{n(mx)}" cy="{n(cy)}" r="3" fill="{BONE}"/>')
    return "".join(out)


def vis_geico(doc, w, h):
    """Thirty-three sources, one ingestion service, two stores."""
    rnd = random.Random(5)
    cy = h * .42
    nx, sx = w * .52, w - 56
    doc.css.append(
        "@keyframes feed{to{stroke-dashoffset:-120}}.feed{animation:feed linear infinite}"
        "@keyframes beat{0%,100%{transform:scale(1)}50%{transform:scale(1.4)}}"
        ".beat{transform-box:fill-box;transform-origin:center;animation:beat 2.4s ease-in-out infinite}"
    )
    lines, sparks = [], []
    for i in range(33):
        y = 20 + i * (h - 92) / 32
        d = f"M16 {n(y)}C{n(nx * .5)} {n(y)} {n(nx * .66)} {n(cy)} {n(nx)} {n(cy)}"
        lines.append(f'<path d="{d}"/>')
        if i % 2 == 0:
            dur = rnd.uniform(2.4, 4.4)
            sparks.append(
                f'<path class="feed" d="{d}" stroke-dasharray="2 118" '
                f'style="animation-duration:{n(dur)}s;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    out = [
        f'<g fill="none" stroke="{BRASS}" stroke-opacity=".3" stroke-width=".7">{"".join(lines)}</g>',
        f'<g fill="none" stroke="{GILT}" stroke-width="1.8" stroke-linecap="round">{"".join(sparks)}</g>',
    ]
    for k, dy in enumerate((-46, 46)):
        d = f"M{n(nx)} {n(cy)}C{n(nx + 50)} {n(cy)} {n(sx - 60)} {n(cy + dy)} {n(sx - 20)} {n(cy + dy)}"
        out.append(f'<path d="{d}" fill="none" stroke="{BRASS}" stroke-opacity=".8" stroke-width="1.2"/>')
        out.append(
            f'<path class="feed" d="{d}" fill="none" stroke="{GILT}" stroke-width="2.4" stroke-linecap="round" '
            f'stroke-dasharray="3 27" style="animation-duration:6s;animation-delay:-{k * 1.3}s"/>'
        )
        y = cy + dy
        out.append(
            f'<g fill="{FELT}" stroke="{GILT}" stroke-width="1.1"><path d="M{n(sx - 16)} {n(y - 12)}V{n(y + 12)}'
            f'A16 6 0 0 0 {n(sx + 16)} {n(y + 12)}V{n(y - 12)}"/><ellipse cx="{n(sx)}" cy="{n(y - 12)}" rx="16" ry="6"/></g>'
        )
        out.append(doc.text(S_BODY, ("Cosmos DB", "Snowflake")[k], sx, y + 34, 10.8, SAGE, anchor="middle"))
    out.append(f'<circle class="beat" cx="{n(nx)}" cy="{n(cy)}" r="5" fill="{GILT}"/>')
    out.append(doc.text(D_NUM, "33", 16, h - 40, 23, GILT))
    out.append(doc.text(S_BODY, "source systems", 16, h - 22, 10.8, MOSS))
    out.append(doc.text(D_NUM, "1", nx, h - 40, 23, GILT, anchor="middle"))
    out.append(doc.text(S_BODY, "ingestion service", nx, h - 22, 10.8, MOSS, anchor="middle"))
    return "".join(out)


# --------------------------------------------------------------------------
# Work plates
# --------------------------------------------------------------------------

PLATES = [
    dict(
        slug="oneams",
        kicker="Own product · in production since September 2026",
        title="OneAMS",
        summary="Membership management for volunteer-run associations, with AI assistants that work "
        "inside the permissions a board sets.",
        stats=[("1,600+", "commits"), ("4,500+", "automated tests"), ("144", "database migrations")],
        vis=vis_oneams,
    ),
    dict(
        slug="aip-signals",
        kicker="Own product · live",
        title="AIP Signals",
        summary="A buying-signal engine that maps more than 127,000 U.S. associations and notices when "
        "one is ready to change how it works.",
        stats=[("1,200+", "commits"), ("4,000+", "automated tests"), ("47", "schema migrations")],
        vis=vis_aip,
    ),
    dict(
        slug="funnels",
        kicker="Go-to-market engineering",
        title="Funnels",
        summary="The path from a first visit to a paying customer, built and tested like any other "
        "system: sign-up, trial, lifecycle email and checkout.",
        stats=[("4", "live sites with a funnel"), ("2", "self-serve product trials"), ("E2E", "tests on the booking path")],
        vis=vis_funnels,
    ),
    dict(
        slug="how-i-ship",
        kicker="Engineering practice",
        title="How I ship",
        summary="I direct AI coding agents in parallel. Each works in its own worktree, and nothing "
        "reaches production without passing a gate I wrote.",
        stats=[("60+", "worktrees at peak"), ("16", "parallel test runners"), ("5", "steps from branch to live")],
        vis=vis_ship,
    ),
    dict(
        slug="geico",
        kicker="At work · Enterprise Data, 2024 to now",
        title="Data at GEICO",
        summary="The backend systems that keep a company’s data moving, visible and compliant, at more "
        "than thirty million messages a day.",
        stats=[("30M+", "messages a day"), ("75%", "less audit risk"), ("$150K", "vendor contract retired")],
        vis=vis_geico,
    ),
]
CTA = "Read how it’s built"


def plate(p, mobile):
    desc = p["summary"] + " " + ", ".join(f"{v} {l}" for v, l in p["stats"]) + "."
    if not mobile:
        w, h = 880, 330
        doc = Doc(w, h, p["title"], desc)
        x = 44
        doc.add(kicker(doc, p["kicker"], x, 54))
        doc.add(doc.text(D_HEAD, p["title"], x, 108, 46, BONE))
        for i, line in enumerate(S_BODY.wrap(p["summary"], 15.5, 392)):
            doc.add(doc.text(S_BODY, line, x, 142 + i * 23.5, 15.5, SAGE))
        for i, (value, label) in enumerate(p["stats"]):
            sx = x + i * 136
            doc.add(num(doc, value, sx, 252, 28))
            doc.add(doc.text(S_BODY, label, sx, 271, 11.6, MOSS))
        cw = S_MED.width(CTA, 12.5)
        doc.add(doc.text(S_MED, CTA, x, 304, 12.5, BRASS))
        doc.add(arrow(x + cw + 26, 300, BRASS))
        px, py, pw, ph = 478, 30, 372, 270
    else:
        w, h = 440, 610
        doc = Doc(w, h, p["title"], desc)
        x = 24
        doc.add(kicker(doc, p["kicker"], x, 46, 11))
        doc.add(doc.text(D_HEAD, p["title"], x, 98, 44, BONE))
        lines = S_BODY.wrap(p["summary"], 16.5, 392)
        for i, line in enumerate(lines):
            doc.add(doc.text(S_BODY, line, x, 132 + i * 24.5, 16.5, SAGE))
        px, py, pw, ph = 24, 240, 392, 236
        for i, (value, label) in enumerate(p["stats"]):
            sx = x + i * 134
            doc.add(num(doc, value, sx, 522, 28))
            for j, line in enumerate(S_BODY.wrap(label, 12.2, 122)):
                doc.add(doc.text(S_BODY, line, sx, 541 + j * 15, 12.2, MOSS))
        cw = S_MED.width(CTA, 13.5)
        doc.add(doc.text(S_MED, CTA, x, 588, 13.5, BRASS))
        doc.add(arrow(x + cw + 26, 583.5, BRASS))
    doc.add(
        f'<g transform="translate({px} {py})"><rect width="{pw}" height="{ph}" rx="12" fill="{FELT}" '
        f'stroke="{BRASS}" stroke-opacity=".16"/>{p["vis"](doc, pw, ph)}</g>'
    )
    return doc


def main():
    OUT.mkdir(exist_ok=True)
    jobs = {"hero": hero, "year": year}
    for p in PLATES:
        jobs[p["slug"]] = lambda mobile, p=p: plate(p, mobile)
    for name, build in jobs.items():
        for mobile in (False, True):
            path = OUT / f"{name}{'-m' if mobile else ''}.svg"
            svg = build(mobile).render()
            path.write_text(svg)
            print(f"{path.relative_to(ROOT)}  {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
