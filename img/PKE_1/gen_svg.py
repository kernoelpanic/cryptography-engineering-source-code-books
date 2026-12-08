#!/usr/bin/env python3
"""Generate the PKE_1 security-game / auction figures as standalone SVGs.

Usage (from img/PKE_1/):  python3 gen_svg.py [outdir]

Every drawing element belongs to a *step*.  For each figure the script writes
  <name>.svg              the complete figure (all steps)
and, for animated figures, additionally
  steps/<name>_step<k>.svg  the figure as it looks after step k, i.e. everything
                          of steps 0..k (the last step equals <name>.svg).
                          The notebook stacks them and reveals steps 1..n as
                          reveal.js fragments; outside reveal.js every step is a
                          complete picture on its own.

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
CYAN = "#0b9ed8"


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
def defs():
    m = []
    for name, col in (("k", BLACK), ("r", RED), ("b", BLUE), ("o", ORANGE)):
        m.append(f'<marker id="a{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                 f'markerHeight="7" orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9 z" fill="{col}"/></marker>')
    return "<defs>" + "".join(m) + "</defs>"


def arrow(x1, y1, x2, y2, col="k", w=1.6, dash=None):
    colour = {"k": BLACK, "r": RED, "b": BLUE, "o": ORANGE}[col]
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="{w}"{d} '
            f'marker-end="url(#a{col})"/>')


def line(x1, y1, x2, y2, col=BLACK, w=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}"{d}/>'


def rect(x, y, w, h, stroke=BLACK, fill="#ffffff", sw=1.6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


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
    """Collects (step, svg-snippet) pairs and writes full figure + step layers."""

    def __init__(self):
        self.items = []
        self.step = 0

    def add(self, *snippets, step=None):
        st = self.step if step is None else step
        for s in snippets:
            self.items.append((st, s))

    def write(self, name, w, h, *, animate=False, max_step=None):
        items = [(s, x) for s, x in self.items if max_step is None or s <= max_step]

        def doc(body):
            bg = '<rect width="100%" height="100%" fill="#ffffff"/>\n'
            return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                    f'font-family="{FONT}">\n{defs()}\n{bg}' + "\n".join(body) + "\n</svg>\n")

        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(doc([x for _, x in items]))
        print("wrote", name + ".svg")
        if animate:
            steps = sorted({s for s, _ in items})
            assert steps == list(range(len(steps))), (name, steps)
            os.makedirs(os.path.join(OUT, "steps"), exist_ok=True)
            for k in steps:
                with open(os.path.join(OUT, "steps", f"{name}_step{k}.svg"), "w") as f:
                    f.write(doc([x for s, x in items if s <= k]))
            print(f"   + {len(steps)} cumulative steps")


# ---------------------------------------------------------------- figures
ADV_X, ADV_W = 100, 200
CH_X, CH_W = 600, 210


def ind_cpa_game(name, *, se=False, cross=False, compact=False, cca=False):
    """IND-CPA (SE / PKE) and IND-CCA games.

    Steps: 0 frame | 1 challenger setup | 2 pk (PKE) | [CCA: Dec queries] |
           LoR query | oracle answers c | [SE: more queries / PKE: one query suffices] |
           output b' | advantage
    """
    F = Fig()
    left = 230 if cca else 0           # extra room on the left for the Dec oracle
    ax, cx = ADV_X + left, CH_X + left
    top = 50 if not compact else 20
    box_h = 400 if not compact else 175
    mid = cx + CH_W / 2
    a_r, c_l = ax + ADV_W, cx
    acx = (a_r + c_l) / 2

    def h_arrow(y, to_right, lab, col="k"):
        if to_right:
            F.add(arrow(a_r + 2, y, c_l - 2, y, col))
        else:
            F.add(arrow(c_l - 2, y, a_r + 2, y, col))
        F.add(text(acx, y - 10, lab, color=RED if col == "r" else BLACK))

    # step 0: frame
    if not compact:
        F.add(text(ax + ADV_W / 2, top - 14, "Adversary"), text(cx + CH_W / 2, top - 14, "Challenger"))
    F.add(rect(ax, top, ADV_W, box_h), rect(cx, top, CH_W, box_h), adversary(ax + ADV_W / 2, top + box_h / 2))
    F.add(line(cx, top + 90, cx + CH_W, top + 90, dash="6,4"))

    # step 1: challenger setup
    F.step = 1
    F.add(text(mid, top + 35, r"\i{b} ←_{$} {0,1}"))
    if se:
        F.add(text(mid, top + 72, r"\i{K} ←_{$} \b{KGen}"))
    else:
        F.add(text(mid, top + 72, r"\r{(\i{pk},\i{sk})} ←_{$} \b{KGen}"))

    # step 2: public key goes to the adversary
    if not se:
        F.step += 1
        h_arrow(top + 66, False, r"\i{pk}", "r" if not compact and not cca else "k")

    # CCA: decryption oracle, many queries
    if cca:
        F.step += 1
        dx, dy, dw, dh = 20, top + 5, 160, 90
        F.add(rect(dx, dy, dw, dh, stroke=RED))
        F.add(text(dx + dw / 2, dy + dh / 2 + 8, r"\b{Dec}(\i{sk},·)", color=RED))
        F.add(arrow(ax - 2, dy + 28, dx + dw + 2, dy + 28, "r"))
        F.add(text((ax + dx + dw) / 2, dy + 18, r"\i{c}’", color=RED))
        F.add(arrow(dx + dw + 2, dy + 70, ax - 2, dy + 70, "r"))
        F.add(text((ax + dx + dw) / 2, dy + 60, r"\i{m}/⊥", color=RED))
        F.add(rect(30, top + 165, 160, 42, stroke=ORANGE, fill=CYAN, sw=2.5))
        F.add(text(110, top + 193, "Many queries!", color="#ffff99"))
        F.add(f'<path d="M150,{top + 163} L156,{top + 140} L160,{top + 102}" stroke="{ORANGE}" '
              f'stroke-width="2" fill="none" marker-end="url(#ao)"/>')

    # LoR query
    F.step += 1
    F.add(text(cx + 12, top + 122, r"\u{LoR oracle}", anchor="start"))
    if se:
        h_arrow(top + 140, True, r"LoR(\i{m}_{0},\i{m}_{1}) s.t. |\i{m}_{0}|=|\i{m}_{1}|")
    else:
        h_arrow(top + 130, True, r"LoR(\i{m}_{0},\i{m}_{1})")

    # oracle answers
    F.step += 1
    if se:
        F.add(text(mid, top + 158, r"\i{c} ←_{$} \b{Enc}(\i{K},\i{m}_{\i{b}})"))
        h_arrow(top + 185, False, r"\i{c}")
    else:
        F.add(text(mid, top + 158, r"\i{c} ←_{$} \b{Enc}(\r{\i{pk}},\i{m}_{\i{b}})"))
        h_arrow(top + 170, False, r"\i{c}")
    if cca:
        F.add(rect(cx + 75, top + box_h + 22, 135, 42, stroke=ORANGE, fill=CYAN, sw=2.5))
        F.add(text(cx + 142, top + box_h + 50, "One query", color="#ffff99"))
        F.add(f'<path d="M{cx + 73},{top + box_h + 30} L{acx + 60},{top + box_h - 2} L{acx + 25},{top + 178}" '
              f'stroke="{ORANGE}" stroke-width="2" fill="none" marker-end="url(#ao)"/>')

    # SE: further queries / PKE: one query suffices
    if se:
        F.step += 1
        F.add(line(acx, top + 215, acx, top + 350, dash="6,4"))
    if cross:
        F.step += 1
        F.add(line(acx, top + 230, acx, top + 400, dash="6,4"))
        F.add(f'<path d="M{acx - 115},{top + 240} L{acx + 115},{top + 380} M{acx - 115},{top + 380} '
              f'L{acx + 115},{top + 240}" stroke="{RED}" stroke-width="7" fill="none"/>')
        for i, t in enumerate(["only one LoR", "query necessary", r"(since \i{A} has \i{pk})"]):
            F.add(text(mid, top + 265 + 33 * i, t, color=RED))

    # output
    bottom = top + box_h
    F.step += 1
    F.add(output(ax + ADV_W / 2, bottom, r"\i{b}’"))
    H = bottom + 50

    # advantage (not shown in the compact textbook-RSA variant)
    if not compact or cca:
        F.step += 1
        sub = "SE" if se else "PKE"
        sup = r"\r{IND-CCA}" if cca else "IND-CPA"
        F.add(adv_bar((ax + cx + CH_W) / 2, bottom + 52,
                      rf"Adv\ss{{{sub}}}{{{sup}}}(\i{{A}}) := 2|Pr[\i{{b}}’=\i{{b}}] – ½|."))
        H = bottom + 115
    F.write(name, cx + CH_W + 20, H, animate=True)


def ow_game(name, nobar_name, *, rsa=False):
    """OW-CPA game resp. RSA problem.  Steps: 0 frame | 1 challenger | 2 send | 3 output | 4 advantage"""
    F = Fig()
    top, box_h = 20, 175
    ax, cx = ADV_X, CH_X
    cw = 250 if rsa else CH_W
    F.add(rect(ax, top, ADV_W, box_h), rect(cx, top, cw, box_h), adversary(ax + ADV_W / 2, top + box_h / 2))
    mid = cx + cw / 2
    a_r = ax + ADV_W
    acx = (a_r + cx) / 2
    y = top + 95
    if rsa:
        F.add(text(mid, top + 75, r"choose \r{\i{N},\i{e}} as in RSA"),
              text(mid, top + 108, r"\r{\i{x} ←_{$} \b{Z}_{\i{N}}^{*}}"), step=1)
        F.add(arrow(cx - 2, y, a_r + 2, y), text(acx, y - 12, r"\r{\i{N}, \i{e}, \i{y} = \i{x}^{\i{e}} mod \i{N}}"),
              step=2)
        out_lab = r"\i{x}’"
        adv = r"Adv^{RSA}(\i{A}) := Pr[\i{x}’=\i{x}] ."
    else:
        F.add(text(mid, top + 52, r"(\i{pk},\i{sk}) ←_{$} \b{KGen}"),
              text(mid, top + 90, r"\r{\i{m} ←_{$} M}"),
              text(mid, top + 128, r"\r{\i{c} ←_{$} \b{Enc}(\i{pk},\i{m})}"), step=1)
        F.add(arrow(cx - 2, y, a_r + 2, y), text(acx, y - 12, r"\i{pk}, \r{\i{c}}"), step=2)
        out_lab = r"\r{\i{m}’}"
        adv = r"Adv\ss{PKE}{\r{OW-CPA}}(\i{A}) := \r{Pr[\i{m}’=\i{m}] – 1/|M|} ."
    bottom = top + box_h
    F.add(output(ax + ADV_W / 2, bottom, out_lab), step=3)
    F.add(adv_bar((ax + cx + cw) / 2, bottom + 52, adv), step=4)
    F.write(name, cx + cw + 20, bottom + 115, animate=True)
    F.write(nobar_name, cx + cw + 20, bottom + 50, max_step=3)


def auction(name, *, attack=False):
    F = Fig()
    bw, bh = 90, 55

    def box(x, y, lab):
        return rect(x, y, bw, bh, stroke=YELLOW_STROKE, fill=YELLOW_FILL, sw=2) + text(x + bw / 2, y + bh / 2 + 8, lab)

    hx, hy = 330, 20
    b1x, b1y = 170, 120
    b2x, b2y = 490, 120
    F.add(box(hx, hy, r"\b{H}"), box(b1x, b1y, r"\b{B}_{1}"), box(b2x, b2y, r"\b{B}_{2}"))
    F.add(arrow(b1x + 80, b1y - 5, hx - 8, hy + bh - 5, "b", w=3))
    F.add(arrow(b2x + 10, b2y - 5, hx + bw + 8, hy + bh - 5, "b", w=3))
    F.add(text(b1x + 60, hy + 75, r"\i{c}_{1} ← \b{Enc}(\i{pk}_{\b{H}},\i{x}_{1})", anchor="end"))
    if attack:
        F.add(text(b2x + 30, hy + 75, r"\i{c}_{2} = \i{c}_{1} ·2^{\i{e}} mod \i{N}", anchor="start"))
        # little red devil horns on the malicious bidder
        for hx0, sgn in ((b2x, -1), (b2x + bw, 1)):
            F.add(f'<path d="M{hx0 - 6 * sgn},{b2y - 2} L{hx0 + 8 * sgn},{b2y - 14} L{hx0 + 2 * sgn},{b2y + 4} z" fill="{RED}"/>')
    else:
        F.add(text(b2x + 20, hy + 75, r"\i{c}_{2} ← \b{Enc}(\i{pk}_{\b{H}},\i{x}_{2})", anchor="start"))
    F.write(name, 820, 195)


ind_cpa_game("ind_cpa_se", se=True)
ind_cpa_game("ind_cpa_pke", cross=True)
ind_cpa_game("ind_cpa_rsa", compact=True)
ind_cpa_game("ind_cca_pke", cca=True, compact=True)
ow_game("ow", "ow_nobar")
ow_game("rsa_problem", "rsa_problem_nobar", rsa=True)
auction("auction")
auction("auction_attack", attack=True)
