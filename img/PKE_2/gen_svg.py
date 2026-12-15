#!/usr/bin/env python3
"""Generate the PKE_2 figures (OAEP, key exchange, DDH game, ElGamal reduction,
hybrid encryption game) as standalone SVGs.

Usage (from img/PKE_2/):  python3 gen_svg.py [outdir]

Same conventions as ../PKE_1/gen_svg.py:  every drawing element belongs to a
*step*.  For each figure the script writes
  <name>.svg                the complete figure (all steps)
and, for animated figures, additionally
  steps/<name>_step<k>.svg  the figure as it looks after step k.
The notebook stacks the step files and reveals steps 1..n as reveal.js
fragments; outside reveal.js every step is a complete picture on its own.

In addition to PKE_1, an element can be given ``until=k``: it is then only
visible in steps <= k.  This allows a later step to *replace* a label (e.g.
"X = g^x" becomes "pk = X = g^x").

Text markup (mini language):
  \\i{..} italic   \\b{..} bold   \\r{..} red   \\u{..} underline
  _{..} subscript   ^{..} superscript   \\ss{sub}{sup} stacked sub+superscript
"""
import os
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)

FONT = "'Source Sans Pro','Source Sans 3',Carlito,Calibri,'Liberation Sans',Arial,sans-serif"
RED = "#c9211e"
BLACK = "#000000"
GREEN = "#b4d844"
BLUE = "#1b8ccc"
ORANGE = "#f39c12"
YELLOW_FILL = "#ffffcc"
YELLOW_STROKE = "#f0a030"
PINK_FILL = "#f4a6a6"        # adversary / eavesdropper boxes
LIME_FILL = "#f5f7d4"        # reduction ("outer adversary") box
GREY = "#777777"


# ---------------------------------------------------------------- text markup
def parse(s, style=None):
    """Return list of (text, style) segments."""
    style = dict(style or {"i": False, "b": False, "r": False, "u": False, "shift": 0, "small": False})
    out = []
    buf = ""
    k = 0

    def group(pos):
        assert s[pos] == "{", (s, pos)
        depth, j = 0, pos
        while True:
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    return s[pos + 1:j], j + 1
            j += 1

    while k < len(s):
        c = s[k]
        if c == "\\" and s[k + 1:k + 3] == "ss":
            if buf:
                out.append((buf, dict(style))); buf = ""
            sub, k2 = group(k + 3)
            sup, k3 = group(k2)
            st = dict(style); st["shift"] = 1; st["small"] = True
            subsegs = parse(sub, st)
            st2 = dict(style); st2["shift"] = -1; st2["small"] = True
            supsegs = parse(sup, st2)
            out.extend(subsegs)
            w = sum(text_width(t, x) for t, x in subsegs)
            supsegs[0] = (supsegs[0][0], dict(supsegs[0][1], dx=-w))
            out.extend(supsegs)
            k = k3
        elif c == "\\" and s[k + 1] in "ibru" and s[k + 2] == "{":
            if buf:
                out.append((buf, dict(style))); buf = ""
            key = s[k + 1]
            inner, k = group(k + 2)
            st = dict(style)
            st[key] = True
            out.extend(parse(inner, st))
        elif c in "_^" and k + 1 < len(s) and s[k + 1] == "{":
            if buf:
                out.append((buf, dict(style))); buf = ""
            inner, k = group(k + 1)
            st = dict(style); st["shift"] = 1 if c == "_" else -1; st["small"] = True
            out.extend(parse(inner, st))
        else:
            buf += c
            k += 1
    if buf:
        out.append((buf, dict(style)))
    return out


def text_width(t, st, size=22):
    sz = size * (0.62 if st.get("small") else 1)
    return len(t) * sz * 0.5


def text(x, y, s, size=22, anchor="middle", color=BLACK, extra=""):
    segs = parse(s)
    parts = []
    cur_shift = 0.0
    for t, st in segs:
        sz = size * (0.62 if st["small"] else 1)
        target = {0: 0, 1: 0.28 * size, -1: -0.40 * size}[st["shift"]]
        dy = target - cur_shift
        cur_shift = target
        attrs = []
        if dy:
            attrs.append(f'dy="{dy:.1f}"')
        if st.get("dx"):
            attrs.append(f'dx="{st["dx"]:.1f}"')
        if st["small"]:
            attrs.append(f'font-size="{sz:.1f}"')
        if st["i"]:
            attrs.append('font-style="italic"')
        if st["b"]:
            attrs.append('font-weight="bold"')
        if st["r"]:
            attrs.append(f'fill="{RED}"')
        if st["u"]:
            attrs.append('text-decoration="underline"')
        parts.append(f'<tspan {" ".join(attrs)}>{escape(t)}</tspan>')
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
            f'fill="{color}" xml:space="preserve" {extra}>' + "".join(parts) + "</text>")


# ---------------------------------------------------------------- primitives
COLOURS = {"k": BLACK, "r": RED, "b": BLUE, "o": ORANGE, "g": GREY}


def defs():
    m = []
    for name, col in COLOURS.items():
        m.append(f'<marker id="a{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                 f'markerHeight="7" orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9 z" fill="{col}"/></marker>')
    return "<defs>" + "".join(m) + "</defs>"


def arrow(x1, y1, x2, y2, col="k", w=1.6, dash=None, both=False):
    colour = COLOURS[col]
    d = f' stroke-dasharray="{dash}"' if dash else ""
    s = f' marker-start="url(#a{col})"' if both else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="{w}"{d}{s} '
            f'marker-end="url(#a{col})"/>')


def poly_arrow(points, col="k", w=1.6, dash=None, head=True):
    """Polyline through points, arrow head at the last point."""
    colour = COLOURS[col]
    d = f' stroke-dasharray="{dash}"' if dash else ""
    pts = " ".join(f"{x},{y}" for x, y in points)
    h = f' marker-end="url(#a{col})"' if head else ""
    return f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{w}"{d}{h}/>'


def line(x1, y1, x2, y2, col=BLACK, w=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}"{d}/>'


def rect(x, y, w, h, stroke=BLACK, fill="#ffffff", sw=1.6, rx=0):
    r = f' rx="{rx}"' if rx else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{r} fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}"/>')


def party(x, y, w, h, label, kind="party", size=24):
    """Coloured box with a centred label: kind = party | adv."""
    fill, stroke = {"party": (YELLOW_FILL, YELLOW_STROKE), "adv": (PINK_FILL, RED)}[kind]
    return rect(x, y, w, h, stroke=stroke, fill=fill, sw=2) + text(x + w / 2, y + h / 2 + 8, label, size=size)


def xor(cx, cy, r=11):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff" stroke="{BLACK}" stroke-width="1.6"/>'
            + line(cx - r, cy, cx + r, cy) + line(cx, cy - r, cx, cy + r))


def dot(cx, cy, r=4):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{BLACK}"/>'


def block_arrow(x, y, w, h):
    """Fat blue 'translates to' arrow, (x,y) = left end of the shaft centre."""
    sh = h * 0.45
    pts = [(x, y - sh / 2), (x + w * 0.65, y - sh / 2), (x + w * 0.65, y - h / 2), (x + w, y),
           (x + w * 0.65, y + h / 2), (x + w * 0.65, y + sh / 2), (x, y + sh / 2)]
    return (f'<polygon points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="{BLUE}" '
            f'stroke="{ORANGE}" stroke-width="2"/>')


def adversary(cx, cy):
    """Name of the adversary, centred in its box."""
    return text(cx, cy + 18, r"\i{A}", size=52)


def output(x, y, label, length=70):
    """Adversary output: down then right with arrow, label at the end."""
    return (line(x, y, x, y + 30) + arrow(x, y + 30, x + length, y + 30)
            + text(x + length + 8, y + 37, label, anchor="start"))


def adv_bar(cx, y, s, w=420):
    return rect(cx - w / 2, y, w, 46, stroke="none", fill=GREEN) + text(cx, y + 31, s)


class Fig:
    """Collects (step, until, svg-snippet) triples and writes full figure + step layers."""

    def __init__(self):
        self.items = []
        self.step = 0

    def add(self, *snippets, step=None, until=None):
        st = self.step if step is None else step
        for s in snippets:
            self.items.append((st, until, s))

    def visible(self, k):
        return [x for s, u, x in self.items if s <= k and (u is None or k <= u)]

    def write(self, name, w, h, *, animate=False):
        def doc(body):
            bg = '<rect width="100%" height="100%" fill="#ffffff"/>\n'
            return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                    f'font-family="{FONT}">\n{defs()}\n{bg}' + "\n".join(body) + "\n</svg>\n")

        steps = sorted({s for s, _, _ in self.items})
        assert steps == list(range(len(steps))), (name, steps)
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(doc(self.visible(steps[-1])))
        print("wrote", name + ".svg")
        if animate:
            os.makedirs(os.path.join(OUT, "steps"), exist_ok=True)
            for k in steps:
                with open(os.path.join(OUT, "steps", f"{name}_step{k}.svg"), "w") as f:
                    f.write(doc(self.visible(k)))
            print(f"   + {len(steps)} cumulative steps")


# ---------------------------------------------------------------- figures
def oaep():
    """OAEP padding as two-round Feistel network.
    Steps: 0 inputs | 1 first round (G) | 2 second round (H) | 3 output s||t"""
    F = Fig()
    L, R = 130, 410                  # x of left / right lane
    top, bh = 20, 44
    F.add(rect(30, top, 200, bh, fill="#e8e8e8"), rect(230, top, 260, bh, fill="#e8e8e8"),
          text(L, top + 30, r"\i{m} ‖ 0^{\i{k}}"), text(R, top + 30, r"\i{r}"))
    F.add(text(500, top + 30, r"(\i{r} random)", size=18, anchor="start", color=GREY))

    # round 1: t = m||0^k xor G(r)
    F.step = 1
    y1 = 130
    F.add(line(L, top + bh, L, y1 - 11), line(R, top + bh, R, y1), dot(R, y1))
    F.add(arrow(R, y1, 306, y1), rect(236, y1 - 22, 68, 44, rx=6, fill="#f2f2f2"), text(270, y1 + 8, r"\i{G}"))
    F.add(arrow(236, y1, L + 13, y1), xor(L, y1))
    F.add(text(L - 22, y1 + 70, r"\r{\i{t}}", anchor="end"))
    F.add(text(500, y1 + 8, r"\r{\i{t} = \i{m}‖0^{\i{k}} ⊕ \i{G}(\i{r})}", anchor="start"))

    # round 2: s = r xor H(t)
    F.step = 2
    y2 = 250
    F.add(line(L, y1 + 11, L, y2), dot(L, y2), line(R, y1, R, y2 - 11))
    F.add(arrow(L, y2, 236, y2), rect(236, y2 - 22, 68, 44, rx=6, fill="#f2f2f2"), text(270, y2 + 8, r"\i{H}"))
    F.add(arrow(304, y2, R - 13, y2), xor(R, y2))
    F.add(text(R + 22, y2 + 50, r"\r{\i{s}}", anchor="start"))
    F.add(text(500, y2 + 8, r"\r{\i{s} = \i{r} ⊕ \i{H}(\i{t})}", anchor="start"))

    # output: lanes cross, padded value is s || t
    F.step = 3
    y3, yb = 330, 390
    F.add(line(L, y2, L, y3), line(R, y2 + 11, R, y3))
    F.add(arrow(L, y3, R, yb - 2), arrow(R, y3, L, yb - 2))
    F.add(rect(30, yb, 200, bh, fill="#e8e8e8"), rect(230, yb, 260, bh, fill="#e8e8e8"),
          text(L, yb + 30, r"\i{s}"), text(R, yb + 30, r"\i{t}"))
    F.add(text(500, yb + 30, r"\b{pad}_{OAEP}(\i{m},\i{r}) = \i{s} ‖ \i{t}", anchor="start"))
    F.write("oaep", 800, yb + bh + 15, animate=True)


def oaep_dec():
    """Inverting OAEP padding in Dec (Feistel rounds in reverse order).
    Steps: 0 input rho = s||t | 1 undo round 2 (H) | 2 undo round 1 (G) | 3 check 0^k, output m or ⊥"""
    F = Fig()
    L, R = 130, 410
    top, bh = 20, 44
    F.add(rect(30, top, 200, bh, fill="#e8e8e8"), rect(230, top, 260, bh, fill="#e8e8e8"),
          text(L, top + 30, r"\i{s}"), text(R, top + 30, r"\i{t}"))
    F.add(text(500, top + 30, r"ρ = \i{c}^{\i{d}} mod \i{N} = \i{s} ‖ \i{t}", anchor="start"))

    # undo round 2: r = s xor H(t)
    F.step = 1
    y1 = 130
    F.add(line(L, top + bh, L, y1 - 11), line(R, top + bh, R, y1), dot(R, y1))
    F.add(arrow(R, y1, 306, y1), rect(236, y1 - 22, 68, 44, rx=6, fill="#f2f2f2"), text(270, y1 + 8, r"\i{H}"))
    F.add(arrow(236, y1, L + 13, y1), xor(L, y1))
    F.add(text(L - 22, y1 + 70, r"\r{\i{r}}", anchor="end"))
    F.add(text(500, y1 + 8, r"\r{\i{r} = \i{s} ⊕ \i{H}(\i{t})}", anchor="start"))

    # undo round 1: m||0^k = t xor G(r)
    F.step = 2
    y2 = 250
    F.add(line(L, y1 + 11, L, y2), dot(L, y2), line(R, y1, R, y2 - 11))
    F.add(arrow(L, y2, 236, y2), rect(236, y2 - 22, 68, 44, rx=6, fill="#f2f2f2"), text(270, y2 + 8, r"\i{G}"))
    F.add(arrow(304, y2, R - 13, y2), xor(R, y2))
    F.add(text(500, y2 + 8, r"\r{\i{m}‖0^{\i{k}} = \i{t} ⊕ \i{G}(\i{r})}", anchor="start"))

    # output and redundancy check
    F.step = 3
    yb = 330
    F.add(arrow(L, y2, L, yb - 2), arrow(R, y2 + 11, R, yb - 2))
    F.add(rect(30, yb, 200, bh, fill="#e8e8e8"), rect(230, yb, 260, bh, fill="#e8e8e8"),
          text(L, yb + 30, r"\i{r}"), text(R, yb + 30, r"\i{m} ‖ \r{\b{0}^{\i{k}}?}"))
    F.add(text(500, yb + 12, r"last \i{k} bits all 0 ?", anchor="start"),
          text(500, yb + 42, r"yes → output \i{m},  no → output \r{⊥}", anchor="start"))
    F.write("oaep_dec", 860, yb + bh + 15, animate=True)


def ke_setting():
    F = Fig()
    F.add(party(60, 20, 160, 70, "Alice"), party(500, 20, 160, 70, "Bob"))
    F.add(arrow(224, 55, 496, 55, "b", w=2, both=True))
    F.add(arrow(360, 56, 360, 146, "r", w=2.2), party(305, 148, 110, 55, "Eve", "adv"))
    F.write("ke_setting", 720, 215)


def dh(name, *, pke=False):
    """Diffie-Hellman key exchange; with pke=True the later steps turn it into ElGamal.
    DH steps:  0 parties | 1 X = g^x | 2 Y = g^y | 3 shared K
    PKE steps: 0 full DH | 1 pk = X, sk = x | 2 c = Y | 3 c = (Y, K·m) and decryption"""
    F = Fig()
    ax, bx, y, w, h = 60, 560, 30, 170, 80
    ar, bl = ax + w, bx
    mid = (ar + bl) / 2
    F.add(party(ax, y, w, h, "Alice"), party(bx, y, w, h, "Bob"))
    s1, s2, s3 = (0, 0, 0) if pke else (1, 2, 3)
    small = 17

    F.add(text(ax + 6, y + 20, r"\r{\i{x} ←_{$} \b{Z}_{\i{p}}}", size=small, anchor="start"), step=s1)
    F.add(arrow(ar + 2, y + 22, bl - 2, y + 22, "b"), step=s1)
    F.add(text(mid, y + 14, r"\r{\i{X} = \i{g}^{\i{x}}}"), step=s1, until=0 if pke else None)

    F.add(text(bx + w - 6, y + 20, r"\r{\i{y} ←_{$} \b{Z}_{\i{p}}}", size=small, anchor="end"), step=s2)
    F.add(arrow(bl - 2, y + 62, ar + 2, y + 62, "b"), step=s2)
    F.add(text(mid, y + 54, r"\r{\i{Y} = \i{g}^{\i{y}}}"), step=s2, until=1 if pke else None)

    yk = y + h
    F.add(arrow(ax + w / 2, yk, ax + w / 2, yk + 28, "b"), arrow(bx + w / 2, yk, bx + w / 2, yk + 28, "b"), step=s3)
    F.add(text(ax + w / 2, yk + 54, r"\r{\i{K} = \i{g}^{\i{xy}}}"), step=s3, until=2 if pke else None)
    F.add(text(bx + w / 2, yk + 54, r"\r{\i{K} = \i{g}^{\i{xy}}}"), step=s3)
    H = yk + 70

    if pke:
        # idea 1: Alice's DH message is her public key
        F.add(text(mid, y + 14, r"\r{\i{pk} = \i{X} = \i{g}^{\i{x}}}"), step=1)
        F.add(text(ax + w / 2, y - 8, r"receiver, \r{\i{sk} = \i{x}}", size=20), step=1)
        # idea 2: Bob's DH message is the (first part of the) ciphertext
        F.add(text(mid, y + 54, r"\r{\i{c} = \i{Y} = \i{g}^{\i{y}}}"), step=2, until=2)
        F.add(text(bx + w / 2, y - 8, "sender", size=20), step=2)
        # idea 3: use K as one-time pad in G
        F.add(text(mid, y + 54, r"\r{\i{c} = (\i{Y}, \i{K}·\i{m})}"), step=3)
        F.add(text(bx + w - 6, y + h - 8, r"\r{\i{m} ∈ \b{G}}", size=small, anchor="end"), step=3)
        F.add(text(ax + w / 2, yk + 54, r"\r{\i{K} = \i{Y}^{\i{x}}, \i{m} = \i{c}_{2} / \i{K}}"), step=3)
    F.write(name, bx + w + 40, H, animate=True)


def ke_weak():
    F = Fig()
    F.add(party(60, 20, 160, 60, "Alice"), party(500, 20, 160, 60, "Bob"))
    F.add(arrow(224, 50, 496, 50, "b", w=2, both=True), text(360, 40, r"\i{transcript}", size=20))
    F.add(arrow(360, 51, 360, 108, "r", w=2.2), party(315, 110, 90, 45, r"\i{A}", "adv"))
    F.add(arrow(140, 80, 140, 105, "b"), text(140, 130, r"\r{\i{K}}"))
    F.add(arrow(580, 80, 580, 105, "b"), text(580, 130, r"\r{\i{K}}"))
    F.add(text(360, 185, r"\i{A} gets the transcript and \r{either the real \i{K} or a random key}", size=20))
    F.write("ke_weak", 720, 200)


def ke_mitm():
    F = Fig()
    F.add(party(40, 15, 160, 60, "Alice"), party(305, 20, 110, 50, r"\i{A}", "adv"), party(520, 15, 160, 60, "Bob"))
    F.add(arrow(204, 45, 301, 45, "b", w=2, both=True), arrow(419, 45, 516, 45, "b", w=2, both=True))
    F.write("ke_mitm", 720, 90)


def ddh_game():
    """DDH game.  Steps: 0 frame | 1 challenger | 2 send tuple | 3 output | 4 advantage"""
    F = Fig()
    top, box_h = 20, 200
    ax, aw = 60, 200
    cx, cw = 700, 290
    F.add(rect(ax, top, aw, box_h), rect(cx, top, cw, box_h), adversary(ax + aw / 2, top + box_h / 2))
    mid = cx + cw / 2
    F.add(text(mid, top + 34, r"choose \b{G} = ⟨\i{g}⟩ of order \i{p}"),
          text(mid, top + 70, r"\i{x}, \i{y} ←_{$} \b{Z}_{\i{p}}"),
          text(mid, top + 106, r"\i{b} ←_{$} {0,1}"),
          text(mid, top + 142, r"\i{b} = 0 ⇒ \i{z} ←_{$} \b{Z}_{\i{p}}"),
          text(mid, top + 178, r"\i{b} = 1 ⇒ \i{z} := \i{xy}"), step=1)
    y = top + 100
    F.add(arrow(cx - 2, y, ax + aw + 2, y),
          text((ax + aw + cx) / 2, y - 12,
               r"\b{G}, \i{g}, \i{p}, \r{\i{X} = \i{g}^{\i{x}}, \i{Y} = \i{g}^{\i{y}}, \i{Z} = \i{g}^{\i{z}}}"),
          step=2)
    bottom = top + box_h
    F.add(output(ax + aw / 2, bottom, r"\i{b}’"), step=3)
    F.add(adv_bar((ax + cx + cw) / 2, bottom + 52, r"Adv^{DDH}(\i{A}) := 2|Pr[\i{b}’=\i{b}] – ½| ."), step=4)
    F.write("ddh_game", cx + cw + 20, bottom + 115, animate=True)


def elgamal_reduction():
    """IND-CPA adversary against ElGamal -> DDH adversary.
    Steps: 0 interfaces | 1 pk := g^x | 2 c := (g^y, g^z·m_b) | 3 b'_ddh := [b'_cpa == b_cpa]"""
    F = Fig()
    # ---- left: interface of A_cpa
    lx, ly, lw, lh = 30, 120, 150, 130
    F.add(party(lx, ly, lw, lh, r"\i{A}_{cpa}", "adv", size=34))
    ports = [(r"\i{pk}", False), (r"\i{m}_{0}, \i{m}_{1}", True), (r"\i{c}", False), (r"\i{b}’_{cpa}", True)]
    for k, (lab, out) in enumerate(ports):
        py = ly + 22 + k * 29
        x1, x2 = lx + lw, lx + lw + 55
        F.add(arrow(x1 + 2, py, x2, py, "b") if out else arrow(x2, py, x1 + 2, py, "b"))
        F.add(text(x2 + 8, py + 7, lab, size=20, anchor="start"))
    F.add(block_arrow(310, ly + lh / 2, 60, 40))

    # ---- right: A_ddh running A_cpa internally
    dx, dy, dw, dh = 400, 20, 600, 345
    F.add(rect(dx, dy, dw, dh, stroke=ORANGE, fill=LIME_FILL, sw=2), text(dx + 20, dy + 44, r"\i{A}_{ddh}", size=34,
                                                                         anchor="start"))
    ix, iy, iw, ih = 440, 150, 140, 200
    F.add(party(ix, iy, iw, ih, r"\i{A}_{cpa}", "adv", size=34))
    # DDH challenge comes in on the right, the guess goes out on the right
    tx = dx + dw + 95
    F.add(arrow(tx - 75, 60, dx + dw + 2, 60, "b"),
          text(tx, 56, r"(\i{g}^{\i{x}}, \i{g}^{\i{y}}, \i{g}^{\i{z}})"),
          text(tx, 82, "with", size=18),
          text(tx, 106, r"\i{z} ←_{$} \b{Z}_{\i{p}} or \i{z} = \i{xy}", size=18))
    yo = iy + 30 + 3 * 47             # row of b'_cpa / b'_ddh
    F.add(arrow(dx + dw - 2, yo, dx + dw + 70, yo, "b"), text(dx + dw + 78, yo + 7, r"\i{b}’_{ddh}", anchor="start"))

    # inner ports with their labels (step 0) and what A_ddh feeds in / does with them (steps 1-3)
    px1, px2, cx0 = ix + iw, ix + iw + 95, ix + iw + 110
    rows = [
        (r"\i{pk}", False, 1, r"\r{\i{pk} := \i{g}^{\i{x}}}"),
        (r"\i{m}_{0}, \i{m}_{1}", True, 2, r"\r{\i{b}_{cpa} ←_{$} {0,1}}"),
        (r"\i{c}", False, 2, r"\r{\i{c} := (\i{g}^{\i{y}}, \i{g}^{\i{z}}·\i{m}_{\i{b}_{cpa}})}"),
        (r"\i{b}’_{cpa}", True, 3, r"\r{\i{b}’_{ddh} := [\i{b}’_{cpa} = \i{b}_{cpa}]}"),
    ]
    for k, (lab, out, st, code) in enumerate(rows):
        py = iy + 30 + k * 47
        F.add(arrow(px1 + 2, py, px2, py, "b") if out else arrow(px2, py, px1 + 2, py, "b"), step=0)
        F.add(text((px1 + px2) / 2, py - 7, lab, size=18), step=0)
        F.add(text(cx0, py + 7, code, size=21, anchor="start"), step=st)
    # where the DDH tuple is used / where the guess leaves
    F.add(poly_arrow([(dx + dw, 60), (cx0 + 60, 60), (cx0 + 60, iy + 12)], "b", dash="6,4"), step=1)
    yc = iy + 30 + 2 * 47             # row of c
    F.add(poly_arrow([(dx + dw, 60), (dx + dw - 20, 60), (dx + dw - 20, yc), (cx0 + 200, yc)], "b", dash="6,4"),
          step=2)
    F.add(line(cx0 + 222, yo, dx + dw - 2, yo, BLUE, dash="6,4"), step=3)
    F.write("elgamal_reduction", dx + dw + 190, dy + dh + 15, animate=True)


def hybrid_game():
    """IND-CPA game for HYB, then the intermediate game PART.
    Steps: 0 frame | 1 setup | 2 pk | 3 query | 4 answer | 5 output | 6 switch to PART"""
    F = Fig()
    top, box_h = 50, 330
    ax, aw = 60, 200
    cx, cw = 600, 340
    a_r, c_l = ax + aw, cx
    acx = (a_r + c_l) / 2
    mid = cx + cw / 2
    last = 5

    F.add(text(ax + aw / 2, top - 14, "Adversary"))
    F.add(text(mid, top - 14, r"Challenger: IND-CPA game for HYB"), until=last)
    F.add(rect(ax, top, aw, box_h), rect(cx, top, cw, box_h), adversary(ax + aw / 2, top + box_h / 2))
    F.add(line(cx, top + 90, cx + cw, top + 90, dash="6,4"))

    F.step = 1
    F.add(text(mid, top + 35, r"\i{b} ←_{$} {0,1}"),
          text(mid, top + 72, r"(\i{pk},\i{sk}) ←_{$} \b{KGen}_{PKE}"))
    F.step = 2
    F.add(arrow(c_l - 2, top + 66, a_r + 2, top + 66), text(acx, top + 56, r"\i{pk}_{HYB} = \i{pk}"))
    F.step = 3
    F.add(arrow(a_r + 2, top + 130, c_l - 2, top + 130), text(acx, top + 120, r"(\i{m}_{0},\i{m}_{1})"))
    F.step = 4
    F.add(text(mid, top + 140, r"\i{K} ←_{$} \b{KGen}_{SE}"))
    F.add(text(mid, top + 180, r"\i{c}_{PKE} ←_{$} \b{Enc}_{PKE}(\i{pk},\i{K})"), until=last)
    F.add(text(mid, top + 220, r"\i{c}_{SE} ←_{$} \b{Enc}_{SE}(\i{K},\i{m}_{\i{b}})"))
    F.add(arrow(c_l - 2, top + 250, a_r + 2, top + 250))
    F.add(text(acx, top + 240, r"\i{c}_{HYB} = (\i{c}_{PKE}, \i{c}_{SE})"), until=last)
    F.step = 5
    F.add(output(ax + aw / 2, top + box_h, r"\i{b}’"))
    # PART: like IND-CPA, but the PKE part encrypts 0 instead of K
    F.step = 6
    F.add(text(mid, top - 14, r"Challenger: \r{game PART}"))
    F.add(text(mid, top + 180, r"\r{\i{c}^{*}_{PKE}} ←_{$} \b{Enc}_{PKE}(\i{pk},\r{\b{0}})"))
    F.add(text(acx, top + 240, r"\r{\i{c}^{*}_{HYB}} = (\r{\i{c}^{*}_{PKE}}, \i{c}_{SE})"))
    F.add(text(mid, top + 290, r"\r{\i{c}^{*}_{PKE} independent of \i{K}}", size=20))
    F.write("hybrid_game", cx + cw + 20, top + box_h + 50, animate=True)


oaep()
oaep_dec()
ke_setting()
dh("dh_ke")
dh("dh_pke", pke=True)
ke_weak()
ke_mitm()
ddh_game()
elgamal_reduction()
hybrid_game()
