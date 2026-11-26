"""Theme-aware inline SVG versions of the two §1/§3 figures (were TikZ PNGs on white).

cgrid():   the C-grid stencil for CAu(I,j) (replaces cgrid.tex / cgrid-1.png).
schemes(): the four-scheme share panels, drawn from the measured weights in
           schemes.json (replaces schemes_fig.py / schemes-1.png). Each panel
           refuses to draw unless its shares total exactly 1/4.
All colours are CSS classes resolved from the page's theme tokens.
"""
import json, re
from fractions import Fraction as Fr

U = 100  # px per grid cell
FAINT = True  # draw the §1 stencil faintly behind each four-scheme panel (Chris, 13 Nov)

def _arrow_defs(pfx):
    return ("<defs>" + "".join(
        f'<marker id="{pfx}{k}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path class="{k}f" d="M0,0 L10,5 L0,10 z"/></marker>' for k in ("cu", "cv", "cg")) + "</defs>")

def cgrid():
    # cells: (0..1) and (1..2) in x, (0..1) in y; y up. Screen: x*U+m, (1-y)*U+top
    m, top = 70, 70
    P = lambda x, y: (m + x * U * 1.5, top + (1 - y) * U * 1.5)
    W, H = int(2 * 2 * 0 + m * 2 + 2 * U * 1.5), int(top * 2 + U * 1.5)
    o = [f'<svg viewBox="0 0 {W} {H}" class="figsvg2" role="img" aria-label="C-grid stencil for CAu(I,j): the u point on the face '
         'between cells h(i,j) and h(i+1,j), corner q(I,J) above and q(I,J-1) below, each grouped with the two northward '
         'transports beside it: vh(i,J), vh(i+1,J) above and vh(i,J-1), vh(i+1,J-1) below.">', _arrow_defs("cg_")]
    x0, y0 = P(0, 1); x2, y2 = P(2, 0); xm, _ = P(1, 0)
    o.append(f'<rect class="cell" x="{x0}" y="{y0}" width="{x2-x0}" height="{y2-y0}"/>')
    o.append(f'<line class="cell" x1="{xm}" y1="{y0}" x2="{xm}" y2="{y2}"/>')
    for (cx, lab) in ((0.5, "h(i,j)"), (1.5, "h(i+1,j)")):
        x, y = P(cx, 0.5); o.append(f'<text class="tm" x="{x}" y="{y+5}" text-anchor="middle">{lab}</text>')
    # dashed groups: each corner with its own pair of transports
    for yy in (1, 0):
        gx, gy = P(0.1, yy + (0.42 if yy == 1 else 0.16)); gx2, gy2 = P(1.9, yy - (0.16 if yy == 1 else 0.44))
        o.append(f'<rect class="grp" x="{gx}" y="{gy}" width="{gx2-gx}" height="{gy2-gy}" rx="8"/>')
    # u arrow and label
    ux, uy = P(1, 0.5)
    o.append(f'<rect class="up" x="{ux-6}" y="{uy-6}" width="12" height="12"/>')          # the u-point, as in the animation
    a, b = (ux + 9, uy), P(1.19, 0.5)
    o.append(f'<line class="cu" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" marker-end="url(#cg_cu)"/>')
    x, y = P(1, 0.5); o.append(f'<text class="tu" x="{x}" y="{y+26}" text-anchor="middle">CAu(I,j)</text>')
    # corners
    for (yy, lab, dy) in ((1, "q(I,J)", -14), (0, "q(I,J-1)", 26)):
        x, y = P(1, yy)
        o.append(f'<circle class="qd" cx="{x}" cy="{y}" r="6"/>')
        o.append(f'<text class="tq" x="{x}" y="{y+dy}" text-anchor="middle">{lab}</text>')
    # transports
    for (xx, yy, lab, above) in ((0.5, 1, "vh(i,J)", True), (1.5, 1, "vh(i+1,J)", True),
                                 (0.5, 0, "vh(i,J-1)", False), (1.5, 0, "vh(i+1,J-1)", False)):
        x, y = P(xx, yy)
        o.append(f'<polygon class="vp" points="{x},{y-7} {x-7},{y+5} {x+7},{y+5}"/>')         # the v-point
        a, b = P(xx, yy - 0.11), P(xx, yy + 0.11)
        o.append(f'<line class="cv" x1="{a[0]+16}" y1="{a[1]}" x2="{b[0]+16}" y2="{b[1]}" marker-end="url(#cg_cv)"/>')
        o.append(f'<text class="tv" x="{x}" y="{y-30 if above else y+42}" text-anchor="middle">{lab}</text>')
    o.append("</svg>")
    return "".join(o)

TITLES = {"SADOURNY75_ENERGY": "own corner only", "SADOURNY75_ENSTRO": "both corners beside u",
          "ARAKAWA_HSU90": "three nearest corners", "ARAKAWA_LAMB81": "four corners, unequal shares"}

def _panel(s, W, n, toy=None):
    w = {}
    for k, v in W[s].items():
        mm = re.match(r"vh\(1,0\)\*q\((-?\d),(-?\d)\)", k)
        if mm: w[(int(mm[1]), int(mm[2]))] = Fr(v)
    assert sum(w.values()) == Fr(1, 4), (s, w)          # shares of one transport always total 1/4
    m, top = 34, 26
    P = lambda x, y: (m + (x + 0.5) * U, top + (0.75 - y) * U)   # x in -.5..1.5, y in -.5..0.5
    Wd, H = int(2 * m + 2 * U), int(top + 1.55 * U)
    pf = f"sp{n}_"
    o = [f'<svg viewBox="0 0 {Wd} {H}" class="figsvg2" role="img" aria-label="{s}: the highlighted transport is multiplied by '
         + ", ".join(f"q at corner offset ({di},{dj}) with share {f}" for (di, dj), f in sorted(w.items())) + '.">',
         _arrow_defs(pf)]
    x0, y0 = P(-.5, .5); x2, y2 = P(1.5, -.5); xm, _ = P(.5, 0)
    o.append(f'<rect class="cell" x="{x0}" y="{y0}" width="{x2-x0}" height="{y2-y0}"/><line class="cell" x1="{xm}" y1="{y0}" x2="{xm}" y2="{y2}"/>')
    if FAINT:  # the §1 stencil, faintly: each u-point corner grouped with its own two transports, and the two cells
        for yy, d0, d1 in ((.5, .2, .17), (-.5, .17, .2)):
            gx, gy = P(-.12, yy + d0); gx2, gy2 = P(1.12, yy - d1)
            o.append(f'<rect class="grp faint" x="{gx}" y="{gy}" width="{gx2-gx}" height="{gy2-gy}" rx="8"/>')
        for cx_, lab in ((0, "h(i,j)"), (1, "h(i+1,j)")):
            px, py = P(cx_, -.22); o.append(f'<text class="tm faint" x="{px}" y="{py}" text-anchor="middle">{lab}</text>')
    for x in (-.5, .5, 1.5):
        for y in (-.5, .5):
            px, py = P(x, y); o.append(f'<circle class="qe" cx="{px}" cy="{py}" r="3"/>')
    for (x, y) in ((0, .5), (0, -.5), (1, -.5), (1, .5)):   # v-points at the four face midpoints
        px, py = P(x, y); o.append(f'<polygon class="vp" points="{px},{py-6} {px-6},{py+4} {px+6},{py+4}"/>')
    for (x, y) in ((0, .5), (0, -.5), (1, -.5)):
        a, b = P(x, y - .09), P(x, y + .09)
        o.append(f'<line class="cg" x1="{a[0]+13}" y1="{a[1]}" x2="{b[0]+13}" y2="{b[1]}" marker-end="url(#{pf}cg)"/>')
    ux, uy = P(.5, 0)
    o.append(f'<rect class="up" x="{ux-5}" y="{uy-5}" width="10" height="10"/>')
    a, b = (ux + 8, uy), P(.74, 0)
    o.append(f'<line class="cu" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" marker-end="url(#{pf}cu)"/>')
    px, py = P(.5, 0); o.append(f'<text class="tu" x="{px}" y="{py+22}" text-anchor="middle">u</text>')
    tx, ty = P(1, .5)
    for (di, dj), f in w.items():
        px, py = P(di + .5, dj + .5)
        o.append(f'<line class="share" x1="{tx}" y1="{ty}" x2="{px}" y2="{py}"/>')
    for (di, dj), f in w.items():
        px, py = P(di + .5, dj + .5); r = 4.2 * (float(f) * 4) ** .5 + 2.2
        o.append(f'<circle class="qd" cx="{px}" cy="{py}" r="{r*1.4:.1f}"/>')
        o.append(f'<text class="tq" x="{px}" y="{py-14 if dj == 0 else py+24}" text-anchor="middle">{f.numerator}/{f.denominator}</text>')
    a, b = P(1, .38), P(1, .62)
    o.append(f'<line class="cv" x1="{a[0]+13}" y1="{a[1]}" x2="{b[0]+13}" y2="{b[1]}" marker-end="url(#{pf}cv)"/>')
    foot = ""
    if toy:
        # toy q at every corner (small, on the side away from the share label), toy value of the red transport
        for x in (-.5, .5, 1.5):
            for y in (-.5, .5):
                di, dj = int(x - .5), int(y - .5)
                px, py = P(x, y)
                o.append(f'<text class="tt" x="{px}" y="{py+22 if dj == 0 else py-12}" text-anchor="middle">{toy["q"][(di, dj)]:.3f}</text>')
        px, py = P(1, .5)
        o.append(f'<text class="tv" x="{px}" y="{py+40}" text-anchor="middle">{toy["vh"][(1, 0)]:.0f}</text>')
        qe = sum(float(f) * toy["q"][k] for k, f in w.items())
        terms = " + ".join(f'{f.numerator}/{f.denominator} × {toy["q"][k]:.3f}' for k, f in sorted(w.items(), key=lambda kv: (-kv[0][1], kv[0][0])))
        foot = (f'<p class="pfoot">{terms} = <b>{qe:.3f}</b>; '
                f'× {toy["vh"][(1, 0)]:.0f} = <b>{qe * toy["vh"][(1, 0)]:.1f}</b></p>')
    o.append("</svg>")
    return (f'<figure class="panel"><figcaption><code>{s}</code><span>{TITLES[s]}</span></figcaption>'
            + "".join(o) + foot + "</figure>")

def schemes(path=str(__import__("paths").DATA / "schemes.json"), toys=None):
    W = json.load(open(path))["weights"]
    return '<div class="panels">' + "".join(_panel(s, W, n, (toys or {}).get(s)) for n, s in enumerate(TITLES)) + "</div>"

CSS = """.figt{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.figsvg2{width:100%;display:block;margin:0 auto;font:600 15px ui-monospace,Menlo,Consolas,monospace}
.figt>.figsvg2{max-width:520px}
.figsvg2 text{paint-order:stroke;stroke:var(--card);stroke-width:4px;stroke-linejoin:round}
.figsvg2 .cell{fill:none;stroke:var(--mut);stroke-width:1.2;opacity:.7}
.figsvg2 .grp{fill:none;stroke:var(--gold);stroke-width:1.5;stroke-dasharray:6 5}
.figsvg2 .cu{stroke:var(--cu);stroke-width:3.5}.figsvg2 .cuf{fill:var(--cu)}
.figsvg2 .cv{stroke:var(--cv);stroke-width:3.5}.figsvg2 .cvf{fill:var(--cv)}
.figsvg2 .vp{fill:var(--card);stroke:var(--fg);stroke-width:1.5}.figsvg2 .up{fill:var(--fg);stroke:var(--card);stroke-width:2}
.figsvg2 .cg{stroke:var(--mut);stroke-width:2;opacity:.6}.figsvg2 .cgf{fill:var(--mut)}
.figsvg2 .qd{fill:var(--gold)}.figsvg2 .qe{fill:var(--card);stroke:var(--mut);stroke-width:1.2}
.figsvg2 .faint{opacity:.35}.figsvg2 text.faint{font-size:13px}
.figsvg2 .share{stroke:var(--gold);stroke-width:1.5;opacity:.5}
.figsvg2 .tt{fill:var(--mut);font-size:12px;font-weight:500}.figsvg2 .tm{fill:var(--mut)}.figsvg2 .tu{fill:var(--cu)}.figsvg2 .tq{fill:var(--gold)}.figsvg2 .tv{fill:var(--cv)}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(max-width:520px){.panels{grid-template-columns:minmax(0,1fr)}}
.panel{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;min-width:0}
.panel figcaption{display:flex;flex-direction:column;gap:2px;font:.8rem/1.3 system-ui,sans-serif;color:var(--mut);margin-bottom:4px}
.pfoot{margin:6px 0 0;font:.76rem/1.45 system-ui,sans-serif;color:var(--mut)}.pfoot b{color:var(--fg)}
.fkey{display:flex;flex-wrap:wrap;gap:6px 16px;margin:.4em 0 .8em;font:.8rem/1.4 system-ui,sans-serif;color:var(--mut)}.fkey span{display:inline-flex;align-items:center;gap:6px}
.sw.cvk{background:var(--cv);height:3px;width:16px;border-radius:0}.sw.cgk{background:var(--mut);opacity:.6;height:2px;width:14px;border-radius:0}.sw.qdk{background:var(--gold);border-radius:50%}.sw.qek{border:1.5px solid var(--mut);border-radius:50%}
.panel figcaption code{color:var(--fg);font-size:.82rem;align-self:flex-start}
"""
