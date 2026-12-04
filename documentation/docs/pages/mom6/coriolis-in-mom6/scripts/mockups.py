"""Mock-up figures that stand in for the page's figure placeholders.

Every figure here is drawn from SYNTHETIC numbers (analytic formulas plus made-up
perturbations) to show the planned layout. None of it is model output, and each
figure carries a badge saying so. Replace one at a time as the real runs land.

box(t) is a drop-in for build4.py's placeholder box(t): it picks the mock-up by
keywords in the placeholder text and keeps that text as the caption.
"""
import numpy as np
from contourpy import contour_generator

SCH = ["SADOURNY75_ENERGY", "SADOURNY75_ENSTRO", "ARAKAWA_HSU90",
       "ARAKAWA_LAMB81", "ARAKAWA_LAMB_BLEND", "ROBUST_ENSTRO"]
SHORT = ["ENERGY", "ENSTRO", "AH90", "AL81", "AL_BLEND", "ROBUST"]
F = lambda v: f"{v:.1f}"


def path(xs, ys, close=False):
    s = "M" + " L".join(f"{F(a)},{F(b)}" for a, b in zip(xs, ys))
    return s + (" Z" if close else "")


class Ax:
    """A plot frame in SVG pixels; data -> pixels; draws axes, ticks, labels."""
    def __init__(s, x0, y0, w, h, xl, yl):
        s.x0, s.y0, s.w, s.h, s.xl, s.yl = x0, y0, w, h, xl, yl
    def X(s, v): return s.x0 + (np.asarray(v) - s.xl[0]) / (s.xl[1] - s.xl[0]) * s.w
    def Y(s, v): return s.y0 + s.h - (np.asarray(v) - s.yl[0]) / (s.yl[1] - s.yl[0]) * s.h
    def line(s, x, y, cls, extra=""):
        return f'<path class="{cls}" d="{path(s.X(x), s.Y(y))}" {extra}/>'
    def frame(s, xt=(), yt=(), xlab="", ylab="", title="", fmt="{:g}"):
        o = [f'<rect class="mk-frame" x="{F(s.x0)}" y="{F(s.y0)}" width="{F(s.w)}" height="{F(s.h)}"/>']
        for v in xt:
            x = s.X(v); o.append(f'<line class="mk-tick" x1="{F(x)}" y1="{F(s.y0+s.h)}" x2="{F(x)}" y2="{F(s.y0+s.h+4)}"/>'
                                 f'<text class="mk-t" x="{F(x)}" y="{F(s.y0+s.h+16)}" text-anchor="middle">{fmt.format(v)}</text>')
        for v in yt:
            y = s.Y(v); o.append(f'<line class="mk-grid" x1="{F(s.x0)}" y1="{F(y)}" x2="{F(s.x0+s.w)}" y2="{F(y)}"/>'
                                 f'<text class="mk-t" x="{F(s.x0-6)}" y="{F(y+4)}" text-anchor="end">{fmt.format(v)}</text>')
        if xlab: o.append(f'<text class="mk-t" x="{F(s.x0+s.w/2)}" y="{F(s.y0+s.h+32)}" text-anchor="middle">{xlab}</text>')
        if ylab: o.append(f'<text class="mk-t" transform="translate({F(s.x0-38)},{F(s.y0+s.h/2)}) rotate(-90)" text-anchor="middle">{ylab}</text>')
        if title: o.append(f'<text class="mk-h" x="{F(s.x0)}" y="{F(s.y0-8)}">{title}</text>')
        return "".join(o)
    def contours(s, x, y, z, levels, cls_pos="mk-cp", cls_neg="mk-cn"):
        cg = contour_generator(x, y, z); o = []
        for lv in levels:
            for seg in cg.lines(lv):
                if len(seg) > 2:
                    o.append(f'<path class="{cls_pos if lv > 0 else cls_neg}" d="{path(s.X(seg[:,0]), s.Y(seg[:,1]))}"/>')
        return "".join(o)


def svg(W, H, label, body):
    return f'<svg viewBox="0 0 {W} {H}" class="mk" role="img" aria-label="{label}">{body}</svg>'


def legend(idx=range(6), extra=()):
    it = [f'<span><i class="mk-sw m{k+1}"></i>{SHORT[k]}</span>' for k in idx]
    it += [f'<span><i class="mk-sw {c}"></i>{t}</span>' for c, t in extra]
    return '<div class="mk-leg">' + "".join(it) + "</div>"


# ---------------------------------------------------------------- §2 cascade
def cascade():
    """A tracer band wound up by a swirl whose spin falls off with radius."""
    W, H, P = 680, 220, 150
    o = []; phases = [0, 5, 14, 38]; titles = ["start", "a little later", "later", "streaks at grid size"]
    s = np.linspace(-1.1, 1.1, 900)
    for k, ph in enumerate(phases):
        cx, cy = 20 + k * 165 + P / 2, 30 + P / 2
        def wind(x, y):
            r = np.hypot(x, y); a = np.arctan2(y, x) + ph * np.exp(-2.5 * r * r)
            return cx + r * np.cos(a) * P / 2.3, cy - r * np.sin(a) * P / 2.3
        ax_, ay_ = wind(s, np.full_like(s, 0.09)); bx, by = wind(s[::-1], np.full_like(s, -0.09))
        o.append(f'<circle class="mk-swirl" cx="{F(cx)}" cy="{F(cy)}" r="{F(P/2.05)}"/>')
        if k == 3:
            g = P / 13
            for i in range(-6, 7):
                o.append(f'<line class="mk-gridcell" x1="{F(cx+i*g)}" y1="{F(cy-P/2)}" x2="{F(cx+i*g)}" y2="{F(cy+P/2)}"/>'
                         f'<line class="mk-gridcell" x1="{F(cx-P/2)}" y1="{F(cy+i*g)}" x2="{F(cx+P/2)}" y2="{F(cy+i*g)}"/>')
        o.append(f'<path class="mk-tracer" d="{path(np.r_[ax_, bx], np.r_[ay_, by], True)}"/>')
        o.append(f'<path class="mk-arrow" d="M{F(cx+P/2.05)},{F(cy+8)} l-4,-10 l8,0 z"/>')
        o.append(f'<text class="mk-h" x="{F(cx)}" y="{F(cy+P/2+28)}" text-anchor="middle">{titles[k]}</text>')
    return svg(W, H, "Schematic: a swirl winds a band of tracer into a spiral whose streaks thin until they are one grid cell wide",
               "".join(o))


# ---------------------------------------------------------------- §3 ROBUST / WENO
def robust():
    W, H = 680, 210; o = []; c = 70
    for k, (east, t) in enumerate([(True, "flow towards the east"), (False, "flow towards the west")]):
        x0, y0 = 40 + k * 330, 60
        for i in range(4):
            o.append(f'<rect class="mk-cell" x="{x0+i*c}" y="{y0}" width="{c}" height="{c}"/>')
        pick = (1, 2) if east else (2, 3)
        for i in range(5):
            for yy in (y0, y0 + c):
                o.append(f'<circle class="{"mk-qpick" if i in pick else "mk-qoff"}" cx="{x0+i*c}" cy="{yy}" r="7"/>')
        ux, uy = x0 + 2 * c, y0 + c / 2
        o.append(f'<path class="mk-uarr" d="M{ux-14},{uy} L{ux+14},{uy}"/>'
                 f'<text class="mk-t" x="{ux}" y="{uy+22}" text-anchor="middle">u-point</text>')
        d = 1 if east else -1; fx = x0 + 2 * c
        o.append(f'<path class="mk-flow" d="M{fx-50*d},{y0-25} L{fx+50*d},{y0-25}"/>'
                 f'<path class="mk-arrow" d="M{fx+50*d},{y0-25} l{-10*d},-5 l0,10 z"/>')
        o.append(f'<text class="mk-h" x="{x0}" y="{y0+c+38}">{t}: upstream corners used (filled)</text>')
    return svg(W, H, "Layout mock-up: which corner values an upwind-type scheme uses for eastward and westward flow", "".join(o))


# ---------------------------------------------------------------- §5 rung 1 gyre
def gyre():
    W, H = 680, 300; o = []
    n = 80; x = np.linspace(0, 1, n); y = np.linspace(0, 1, n); XX, YY = np.meshgrid(x, y)
    d = 0.05
    def munk(xx, dd):
        a = np.sqrt(3) * xx / (2 * dd)
        return 1 - xx - np.exp(-xx / (2 * dd)) * (np.cos(a) + np.sin(a) / np.sqrt(3))
    fields = [("no rotation", np.sin(np.pi * XX) * np.sin(np.pi * YY)),
              ("uniform rotation", np.sin(np.pi * XX) * np.sin(np.pi * YY)),
              ("f grows northward", munk(XX, d) * np.sin(np.pi * YY))]
    for k, (t, z) in enumerate(fields):
        a = Ax(20 + k * 150, 40, 130, 130, (0, 1), (0, 1))
        z = z / z.max()
        o.append(a.frame(title=t) + a.contours(x, y, z, np.linspace(0.1, 0.9, 7)))
        if k == 0:
            o.append(f'<text class="mk-t" x="{F(a.x0+65)}" y="{F(a.y0+150)}" text-anchor="middle">west ↔ east</text>')
    a = Ax(520, 40, 140, 190, (0, 6), (-0.25, 1.05))
    xs = np.linspace(0, 6, 200) * d
    ref = np.gradient(munk(xs, d), xs); rmax = ref.max(); ref = ref / rmax
    o.append(a.frame(xt=(0, 2, 4, 6), yt=(0, 0.5, 1), xlab="distance from west wall / δ_M", title="speed across the current"))
    o.append(f'<text class="mk-t" transform="translate({a.x0-34},{a.y0+95}) rotate(-90)" text-anchor="middle">northward speed / max</text>')
    for s, e in enumerate([0.03, 0.02, -0.01, 0.0, 0.005, 0.06]):
        v = np.gradient(munk(xs, d * (1 + e)), xs); v = v / rmax
        o.append(a.line(xs / d, v, f"mk-l m{s+1}"))
    o.append(a.line(xs / d, ref, "mk-ref"))
    return svg(W, H, "Mock-up: three streamfunction maps, then the boundary-current speed profile against the Munk formula",
               "".join(o)) + legend(extra=[("mk-refsw", "formula")])


# ---------------------------------------------------------------- §5 rung 2 vortex
def vortex():
    W, H = 680, 260; a = Ax(70, 30, 560, 180, (0, 50), (0, 2))
    t = np.linspace(0, 50, 300); o = [a.frame(xt=range(0, 51, 10), yt=(0, 0.5, 1, 1.5, 2), xlab="time (rotation periods)",
                                            ylab="largest sea-level change (mm)")]
    for s, (amp, w) in enumerate([(0.8, 0.06), (1.15, 0.05), (0.55, 0.04), (0.45, 0.03), (0.5, 0.03), (1.6, 0.08)]):
        y = amp * (1 - np.exp(-t / 12)) + w * np.sin(2 * np.pi * t / 3.1) * (1 - np.exp(-t / 3))
        o.append(a.line(t, np.clip(y, 0, None), f"mk-l m{s+1}"))
    return svg(W, H, "Mock-up: sea-level drift against time for six schemes", "".join(o)) + legend()


# ---------------------------------------------------------------- §5 rung 3 wave
def wave():
    W, H = 680, 270; a = Ax(70, 30, 330, 190, (0, 2000), (0, 120))
    x = np.linspace(0, 2000, 160); t = np.linspace(0, 120, 120); XX, TT = np.meshgrid(x, t)
    c_true, c_mod = -20.0, -19.2  # km/day; westward
    k = 2 * np.pi / 1000
    z = np.cos(k * (XX - c_mod * TT - 1500))
    o = [a.frame(xt=(0, 500, 1000, 1500, 2000), yt=(0, 40, 80, 120), xlab="distance east (km)", ylab="time (days)",
                 title="wave crests (solid) and troughs (dashed), one scheme"),
         a.contours(x, t, z, (-0.6, -0.3, 0.3, 0.6))]
    o.append(a.line(np.array([1500, 0]), np.array([0, 75]), "mk-ref"))
    o.append(f'<text class="mk-t mk-lbl" x="{F(a.X(1000)+8)}" y="{F(a.Y(25)+4)}">predicted speed</text>')
    rows = [(SHORT[s], e) for s, e in enumerate([-4.1, -2.0, -1.2, -0.9, -1.0, -3.3])]
    y0 = 50; o.append(f'<text class="mk-h" x="440" y="{y0-8}">wave-speed error</text>')
    for i, (nm, e) in enumerate(rows):
        yy = y0 + 18 + i * 24
        o.append(f'<rect class="mk-sw2 m{i+1}" x="440" y="{yy-10}" width="10" height="10"/>'
                 f'<text class="mk-t" x="458" y="{yy}">{nm}</text><text class="mk-t" x="620" y="{yy}" text-anchor="end">{e:+.1f} %</text>')
    return svg(W, H, "Mock-up: time-longitude plot of a westward wave with predicted slope, and a table of speed errors", "".join(o))


# ---------------------------------------------------------------- §6 jet filmstrip
def _jet(t, speck):
    n = 96; x = np.linspace(0, 2, n); y = np.linspace(-0.5, 0.5, 48); XX, YY = np.meshgrid(x, y)
    A = 0.02 * np.exp(1.6 * t) if t < 2 else 0.22
    yc = A * np.sin(2 * np.pi * XX)
    z = (np.exp(-((YY - yc - 0.06) / 0.05) ** 2) - np.exp(-((YY - yc + 0.06) / 0.05) ** 2))
    if t >= 2:
        r = min((t - 2) / 2, 1.0); b = 0 * z
        for cx in (0.25, 1.25):
            b += (np.exp(-((XX - cx) ** 2 + (YY - 0.12) ** 2) / 0.012)
                  - np.exp(-((XX - cx - 0.5) ** 2 + (YY + 0.12) ** 2) / 0.012))
        z = z * (1 - r) + r * b
    if speck:
        rng = np.random.default_rng(1)
        z = z + speck * rng.standard_normal(z.shape) * np.sign(np.sin(37 * XX) * np.sin(41 * YY))
    return x, y, z


def jet():
    W, H = 680, 330; o = []; times = [0, 1.2, 2.6, 4.0]
    rows = [(0, 0.0, "ENERGY"), (1, 0.0, "ENSTRO"), (2, 0.0, "AH90")]
    for r, (s, _, nm) in enumerate(rows):
        o.append(f'<text class="mk-h" x="8" y="{70+r*95}">{nm}</text>')
        for c, t in enumerate(times):
            a = Ax(80 + c * 150, 30 + r * 95, 140, 70, (0, 2), (-0.5, 0.5))
            x, y, z = _jet(t, 0.12 * t / 4 if s == 0 and t > 2 else 0)
            o.append(a.frame(title=f"day {int(t*25)}" if r == 0 else "") + a.contours(x, y, z, (-0.6, -0.3, 0.3, 0.6)))
    return svg(W, H, "Mock-up: film strip of a jet rolling up into eddies, three schemes by four times", "".join(o)) + \
        legend(idx=(), extra=[("mk-cpsw", "spin one way"), ("mk-cnsw", "spin the other way")])


# ---------------------------------------------------------------- §6 energy/enstrophy
def ee():
    W, H = 680, 380; o = []; t = np.linspace(0, 100, 80)
    drift = {  # (energy %, enstrophy %) per scheme at t=100, per version
        "A": [(0.0, 3.0), (-0.8, 0.0), (-0.3, 0.6), (0.0, 0.0), (0.0, 0.1), (-1.5, -2.0)],
        "B": [(0.0, 6.0), (-2.5, 0.0), (-0.9, 1.5), (0.0, 0.0), (0.1, 0.3), (-3.0, -3.5)],
        "C": [(0.4, 8.0), (-3.5, 1.0), (-0.2, 0.8), (1.5, 2.0), (0.3, 0.6), (-2.0, -4.0)]}
    for c, (v, nm) in enumerate([("A", "A · fine"), ("B", "B · coarse"), ("C", "C · thin layer")]):
        for r, (lab, yl) in enumerate([("energy change (%)", (-4, 4)), ("enstrophy change (%)", (-5, 10))]):
            a = Ax(80 + c * 200, 30 + r * 170, 170, 120, (0, 100), yl)
            yt = (-4, 0, 4) if r == 0 else (-5, 0, 5, 10)
            o.append(a.frame(xt=(0, 50, 100), yt=yt, xlab="days" if r == 1 else "",
                             ylab=lab if c == 0 else "", title=nm if r == 0 else ""))
            for s in range(6):
                d = drift[v][s][r]; wob = 0.15 * np.sin(t / 7 + s) * (abs(d) > 0)
                o.append(a.line(t, d * (t / 100) ** 1.3 + wob, f"mk-l m{s+1}"))
    return svg(W, H, "Mock-up: energy and enstrophy change against time, six schemes, versions A B C", "".join(o)) + legend()


# ---------------------------------------------------------------- §6 split solver
def split():
    W, H = 680, 250; o = []; t = np.linspace(0, 100, 80)
    a = Ax(80, 30, 240, 150, (0, 100), (-3, 3))
    o.append(a.frame(xt=(0, 50, 100), yt=(-3, 0, 3), xlab="days", ylab="energy change (%)",
                     title="recipe changed, fast solver on"))
    for s in range(6):
        o.append(a.line(t, (-0.4 + 0.05 * s) * t / 100, f"mk-l m{s+1}"))
    b = Ax(410, 30, 240, 150, (0, 100), (-3, 3))
    o.append(b.frame(xt=(0, 50, 100), yt=(-3, 0, 3), xlab="days", title="fast-solver switch changed, recipe fixed"))
    o.append(b.line(t, -0.4 * t / 100, "mk-l m2") + b.line(t, -2.4 * t / 100, "mk-l mk-alt"))
    return svg(W, H, "Mock-up: two panels comparing the effect of the recipe and of the fast-solver switch", "".join(o)) + \
        legend(extra=[("mk-altsw", "ENSTRO, other fast-solver setting")])


PICK = [("Schematic", cascade), ("ROBUST_ENSTRO", robust), ("Three maps", gyre), ("Sea-level", vortex),
        ("Time–longitude", wave), ("Animation", jet), ("Energy and enstrophy", ee), ("Two small panels", split)]


def box(t):
    import real
    r = real.fig(t)
    if r: return r
    fn = next(f for k, f in PICK if k in t)
    if fn is cascade:
        return (f'<div class="fig figsvg"><div class="mockbadge">Analytical calculation</div>'
                f'<p class="mockcap"><b>What this shows.</b> One steady eddy sits in the middle and never changes. '
                f'A straight band of high \\(q\\) (gold) lies across the eddy and is '
                f'carried round passively, without pushing back on the flow. That is the coffee-and-cream picture from the text: the big '
                f'swirl stays the same size while the streaks get thinner. The swirl and the band are prescribed by formula; the chart on the right applies the two <a class="xref" href="#sec3">§3</a> methods to that state.</p>'
                f'{cascade_anim()}<p class="mockcap">The swirl spins faster near its centre, so it winds the gold band of '
                f'high \\(q\\) into a spiral. Drag the slider or press play. The dashed square on the left is the cell '
                f'enlarged on the right: once streaks are thinner than a cell, the four corner values of \\(q\\) that every '
                f'scheme averages no longer describe them. The chart applies the two <a class="xref" href="#sec3">§3</a> methods to the drawn state '
                f'(a 20 × 20 wrap-round grid, layer thinner inside the gold band, so \\(q\\) is higher there) and adds up the work '
                f'each does on the flow, as a share of the total push. Multiply-then-average gives zero to rounding at every frame; '
                f'average-then-multiply does not.</p>'
                f'<details class="cdet"><summary>What is being computed</summary><ul>'
                f'<li><b>The swirl.</b> A fixed eddy turns each point by an angle φ·exp(−2.5 r²), so it turns fastest at the centre; φ grows as 42 t² while the slider runs from t = 0 to 1. Lengths are scaled so the circle has radius 1.12.</li>'
                f'<li><b>The band.</b> It starts as the strip |y| &lt; 0.09 and is carried passively by that turning. Nothing feeds back on the flow.</li>'
                f'<li><b>The chart’s grid.</b> A 20 × 20 wrap-round grid. Thickness h = 1 − 0.6 × (share of the cell inside the band). Streamfunction ψ = −exp(−2.5 r²)/5 at the corners.</li>'
                f'<li><b>Transports.</b> uh = −(∂ψ/∂y) × (mean h of the two cells beside the face), vh = (∂ψ/∂x) × (mean h).</li>'
                f'<li><b>Corner q.</b> q = 1 / (mean of the four surrounding h): that is f/h with f = 1. Relative vorticity ζ is left out.</li>'
                f'<li><b>The two methods.</b> Multiply then average: CAu = ¼[q(I,J)(vh(i,J)+vh(i+1,J)) + q(I,J−1)(vh(i,J−1)+vh(i+1,J−1))], and the mirror image for CAv with uh and a minus sign. Average then multiply: CAu = ⅛(q(I,J)+q(I,J−1)) × (sum of the four vh), likewise for CAv.</li>'
                f'<li><b>Plotted.</b> Net work Σ(uh·CAu + vh·CAv) over the grid, divided by Σ(|uh·CAu| + |vh·CAv|) for average-then-multiply, as a percentage, at 61 values of φ.</li>'
                f'</ul></details></div>')
    kind = "Schematic, synthetic" if fn is cascade else "Mock-up · synthetic numbers, layout only, not model output"
    return (f'<div class="fig figsvg mock"><div class="mockbadge">{kind}</div>{fn()}'
            f'<p class="mockcap"><b>Planned:</b> {t}</p></div>')


CSS = """
:root{--s1:#0072B2;--s2:#D55E00;--s3:#009E73;--s4:#CC79A7;--s5:#B8860B;--s6:#56B4E9}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){--s1:#6cb6f0;--s2:#ff8a4c;--s3:#3ccb9a;--s4:#e59acb;--s5:#f2b544;--s6:#b5e36b}}
:root[data-theme="dark"]{--s1:#6cb6f0;--s2:#ff8a4c;--s3:#3ccb9a;--s4:#e59acb;--s5:#f2b544;--s6:#b5e36b}
.mock{border:2px dashed var(--ph)}
.mockbadge{display:inline-block;font:600 .72rem system-ui,sans-serif;color:var(--ph);background:var(--phbg);border-radius:6px;padding:2px 8px;margin-bottom:6px}
.realbadge{color:var(--ok);background:var(--okbg)}
.tp-hi{fill:var(--s2)}.tp-lo{fill:var(--s1)}.tp-ring{fill:none;stroke:var(--fg);stroke-width:2.5}.tp-q{stroke:var(--fg);stroke-width:1;opacity:.45}.tp-zoom{fill:none;stroke:var(--fg);stroke-width:1.2;stroke-dasharray:4 3}.tp-tk{fill:var(--mut);font-size:8px}.tp-key{align-items:center;margin:0 0 8px}.tp-scale{display:inline-flex;flex-direction:column;gap:2px}.tp-sw{display:inline-flex;gap:1px;align-items:center}.tp-zero{width:16px!important;height:12px!important;background:var(--card);border:1px solid var(--mut);border-radius:2px}.tp-sl{display:flex;justify-content:space-between;font-size:.72rem}.tp-sl2{font-size:.7rem}.tp-barr{stroke:var(--mut);stroke-width:.6}.tp-z{fill:var(--card)}.tp-tick{stroke:var(--mut);stroke-width:1}.tp-hisw{background:var(--s2)}.tp-losw{background:var(--s1)}
.mockcap{font:.8rem/1.4 system-ui,sans-serif;color:var(--mut);margin:.4em 0 0}
svg.mk{width:100%;height:auto;display:block;font:12px system-ui,sans-serif}
.mk-frame{fill:none;stroke:var(--mut);stroke-width:1}.mk-tick{stroke:var(--mut)}.mk-grid{stroke:var(--line);stroke-width:1}
.mk-t{fill:var(--mut);font-size:12px}.mk-lbl{fill:var(--fg);paint-order:stroke;stroke:var(--card);stroke-width:5px}.mk-h{fill:var(--fg);font-size:13px;font-weight:600}
.mk-l{fill:none;stroke-width:2}.m1{stroke:var(--s1);fill:var(--s1)}.m2{stroke:var(--s2);fill:var(--s2)}.m3{stroke:var(--s3);fill:var(--s3)}
.m4{stroke:var(--s4);fill:var(--s4)}.m5{stroke:var(--s5);fill:var(--s5)}.m6{stroke:var(--s6);fill:var(--s6)}
path.mk-l{fill:none}.mk-ref{fill:none;stroke:var(--fg);stroke-width:2;stroke-dasharray:6 4}
.mk-alt{stroke:var(--s2);stroke-dasharray:3 3}
.mk-cp{fill:none;stroke:var(--s2);stroke-width:1.4}.mk-cn{fill:none;stroke:var(--s1);stroke-width:1.4;stroke-dasharray:4 3}
.mk-swirl{fill:none;stroke:var(--line);stroke-width:2}.mk-arrow{fill:var(--mut)}
.mk-tracer{fill:var(--gold);fill-opacity:.85;stroke:none}.mk-gridcell{stroke:var(--mut);stroke-width:.6;opacity:.6}
.mk-cell{fill:var(--card);stroke:var(--mut)}.mk-qpick{fill:var(--gold);stroke:var(--fg)}.mk-qoff{fill:var(--card);stroke:var(--mut)}
.mk-uarr{stroke:var(--cu);stroke-width:4}.mk-flow{stroke:var(--fg);stroke-width:2;marker-end:none}
.mk-leg{display:flex;flex-wrap:wrap;gap:4px 14px;font:.78rem system-ui,sans-serif;color:var(--fg);margin-top:6px}
.mk-leg span{display:inline-flex;align-items:center;gap:5px}.mk-sw{display:inline-block;width:16px;height:3px;border-radius:2px}
.mk-sw.m1{background:var(--s1)}.mk-sw.m2{background:var(--s2)}.mk-sw.m3{background:var(--s3)}.mk-sw.m4{background:var(--s4)}.mk-sw.m5{background:var(--s5)}.mk-sw.m6{background:var(--s6)}
.mk-refsw{border-top:2px dashed var(--fg);height:0!important}.mk-altsw{border-top:2px dashed var(--s2);height:0!important}
.mk-cpsw{background:var(--s2)}.mk-cnsw{border-top:2px dashed var(--s1);height:0!important}
"""


# ---------------------------------------------------------------- §2 synthesis animation
def cascade_anim():
    """Play/scrub animation: a swirl winds a band of q into streaks over a C-grid; an inset zooms on one
    cell laid out like the §1 stencil (h centre, u/v faces, q corners); the chart applies the two §3 methods
    to the drawn state (40x40 periodic grid, h thinner inside the band) and plots the net work each one does."""
    return r'''<div class="casc">
<svg viewBox="0 0 680 330" class="mk" role="img" aria-label="Animation: a swirl stirs a band of tracer into thinner streaks over a model grid; an inset shows one grid cell with q at its corners; a chart shows the net work done by the two section 3 methods on the drawn state: zero for multiply-then-average, not zero for average-then-multiply">
<defs><clipPath id="cz"><rect x="345" y="30" width="150" height="150"/></clipPath><clipPath id="cm"><circle cx="160" cy="165" r="140"/></clipPath></defs>
<circle class="mk-swirl" cx="160" cy="165" r="140"/>
<g id="cgr"></g><path id="cband" class="mk-tracer" clip-path="url(#cm)"/>
<rect id="czbox" class="mk-zoombox" width="0" height="0"/>
<rect class="mk-cell" x="345" y="30" width="150" height="150"/>
<g clip-path="url(#cz)"><path id="czband" class="mk-tracer"/></g>
<rect class="mk-zcell" x="370" y="55" width="100" height="100"/>
<text class="mk-t" x="420" y="110" text-anchor="middle">h</text>
<rect class="mk-up" x="464" y="99" width="12" height="12"/><text class="mk-t" x="482" y="96">u</text>
<polygon class="mk-vp" points="420,48 413,60 427,60"/><text class="mk-t" x="432" y="47">v</text>
<g id="cq"></g>
<text class="mk-h" x="345" y="200">one grid cell, laid out as in §1</text>
<text id="cqtxt" class="mk-t" x="345" y="218"></text><text id="cqtxt2" class="mk-t" x="345" y="234"></text>
<g id="cbars"></g>
<text id="ctime" class="mk-h" x="20" y="22"></text>
</svg>
<div class="cctl"><button type="button" id="cplay">▶ play</button><input id="cslide" type="range" min="0" max="1000" value="0" aria-label="time"></div>
<script>(function(){
const S='http://www.w3.org/2000/svg',$=id=>document.getElementById(id),PH=42,cx=160,cy=165,R=140/1.12,N=10,g=280/N;
const wind=(x,y,ph)=>{const r=Math.hypot(x,y),a=Math.atan2(y,x)+ph*Math.exp(-2.5*r*r);return[r*Math.cos(a),r*Math.sin(a)]};
const inband=(X,Y,ph)=>{const r=Math.hypot(X,Y),a=Math.atan2(Y,X)-ph*Math.exp(-2.5*r*r);return Math.abs(r*Math.sin(a))<0.09&&r<1.12};
let gr='';for(let i=0;i<=N;i++){const p=20+i*g;gr+=`<line class="mk-gridcell" x1="${p}" y1="25" x2="${p}" y2="305"/><line class="mk-gridcell" x1="20" y1="${p+5}" x2="300" y2="${p+5}"/>`}
$('cgr').innerHTML=gr;
const zc=[(20+6.5*g-cx)/R,(cy-(25+3.5*g))/R],zs=g*0.75/R; // zoom centre (model units) and half-size of the zoom window
function band(ph,map){const pts=[];for(let k=0;k<=900;k++){const s=-1.12+2.24*k/900;pts.push(wind(s,0.09,ph))}
 for(let k=900;k>=0;k--){const s=-1.12+2.24*k/900;pts.push(wind(s,-0.09,ph))}
 return 'M'+pts.map(p=>map(p).map(v=>v.toFixed(1)).join(',')).join(' L')+' Z'}
const big=p=>[cx+p[0]*R,cy-p[1]*R],zoom=p=>[420+(p[0]-zc[0])/zs*75,105-(p[1]-zc[1])/zs*75];
function seen(ph){let m=0,m2=0,n=0;const c=100;for(let i=0;i<N;i++)for(let j=0;j<N;j++){let s=0;for(let a=0;a<4;a++)for(let b=0;b<4;b++){
 const X=(20+(i+(a+.5)/4)*g-cx)/R,Y=(cy-(25+(j+(b+.5)/4)*g))/R;s+=inband(X,Y,ph)?1:0}s/=16;m+=s;m2+=s*s;n++}
 m/=n;return (m2/n-m*m)}
const M=20,dd=2.24/M;
function work(ph){const h=[],ps=[],tr=(X,Y)=>inband(X,Y,ph)?1:0,P=(i,j)=>[((i%M)+M)%M,((j%M)+M)%M];
 for(let j=0;j<M;j++){h.push([]);ps.push([]);for(let i=0;i<M;i++){const X=-1.12+(i+.5)*dd,Y=-1.12+(j+.5)*dd;
  h[j].push(1-0.6*(tr(X-dd/4,Y-dd/4)+tr(X+dd/4,Y-dd/4)+tr(X-dd/4,Y+dd/4)+tr(X+dd/4,Y+dd/4))/4);
  const x=-1.12+(i+1)*dd,y=-1.12+(j+1)*dd;ps[j].push(-Math.exp(-2.5*(x*x+y*y))/5)}}
 const H=(i,j)=>{[i,j]=P(i,j);return h[j][i]},S=(i,j)=>{[i,j]=P(i,j);return ps[j][i]};
 const uh=(I,j)=>-(S(I,j)-S(I,j-1))/dd*(H(I,j)+H(I+1,j))/2, vh=(i,J)=>(S(i,J)-S(i-1,J))/dd*(H(i,J)+H(i,J+1))/2;
 const q=(I,J)=>4/(H(I,J)+H(I+1,J)+H(I,J+1)+H(I+1,J+1));
 let we=0,wn=0,sc=0;for(let j=0;j<M;j++)for(let i=0;i<M;i++){const I=i,J=j;
  const ue=.25*(q(I,J)*(vh(I,J)+vh(I+1,J))+q(I,J-1)*(vh(I,J-1)+vh(I+1,J-1))), un=.125*(q(I,J)+q(I,J-1))*(vh(I,J)+vh(I+1,J)+vh(I,J-1)+vh(I+1,J-1));
  const ve=-.25*(q(I,J)*(uh(I,j)+uh(I,j+1))+q(I-1,J)*(uh(I-1,j)+uh(I-1,j+1))), vn=-.125*(q(I,J)+q(I-1,J))*(uh(I,j)+uh(I,j+1)+uh(I-1,j)+uh(I-1,j+1));
  we+=uh(I,j)*ue+vh(i,J)*ve;wn+=uh(I,j)*un+vh(i,J)*vn;sc+=Math.abs(uh(I,j)*un)+Math.abs(vh(i,J)*vn)}
 return [we/sc*100,wn/sc*100]}
const WE=[],WT=[];for(let k=0;k<=60;k++){const w=work(PH*(k/60)**2);WE.push(w[0]);WT.push(w[1])}
const wmax=Math.max(1e-9,...WT.map(Math.abs),...WE.map(Math.abs)),WY=v=>120-v/wmax*70;
{let o='<text class="mk-h" x="520" y="34">net push by Coriolis</text><text class="mk-t" x="520" y="50">(true ocean: exactly 0)</text>'+`<text class="mk-t" x="525" y="54" text-anchor="end"></text><text class="mk-t" x="526" y="70">±${wmax.toFixed(2)} %</text>`+''+
 '<line class="mk-grid" x1="530" y1="120" x2="670" y2="120"/><text class="mk-t" x="525" y="124" text-anchor="end">0</text>';
 const pl=a=>'M'+a.map((v,k)=>(530+140*k/60).toFixed(1)+','+WY(v).toFixed(1)).join(' L');
 o+=`<path class="mk-l m1" d="${pl(WE)}"/><path class="mk-l m2" d="${pl(WT)}"/><circle id="cdot" class="m2" r="4" cx="530" cy="120"/>`;
 o+='<text class="mk-t" x="530" y="214">time →</text>'+
  '<rect class="m1" x="520" y="232" width="12" height="4"/><text class="mk-t" x="538" y="238">energy: exactly 0</text>'+
  '<rect class="m2" x="520" y="252" width="12" height="4"/><text class="mk-t" x="538" y="258">enstrophy: not 0</text>'+
  '<text class="mk-t" x="520" y="284">For enstrophy the</text><text class="mk-t" x="520" y="300">roles swap (§3).</text>';
 $('cbars').innerHTML=o}
const z0=seen(0);
function draw(f){const ph=PH*f*f;$('cband').setAttribute('d',band(ph,big));$('czband').setAttribute('d',band(ph,zoom));
 const zb=big([zc[0]-zs,zc[1]+zs]);const zr=$('czbox');zr.setAttribute('x',zb[0]);zr.setAttribute('y',zb[1]);zr.setAttribute('width',2*zs*R);zr.setAttribute('height',2*zs*R);
 let q='',hit=0;[[370,55],[470,55],[370,155],[470,155]].forEach(([x,y])=>{const X=zc[0]+(x-420)/75*zs,Y=zc[1]-(y-105)/75*zs,b=inband(X,Y,ph);hit+=b;
  q+=`<circle class="${b?'mk-qpick':'mk-qoff'}" cx="${x}" cy="${y}" r="8"/>`});$('cq').innerHTML=q;
 $('cqtxt').textContent=hit==0||hit==4?'all four corner q agree:':hit+' of 4 corners in a streak:';$('cqtxt2').textContent=hit==0||hit==4?'averaging is harmless':'the average blurs it';
 $('cdot').setAttribute('cx',(530+140*f).toFixed(1));$('cdot').setAttribute('cy',WY(WT[Math.round(f*60)]).toFixed(1));$('ctime').textContent=f<0.02?'start':(f<0.98?'stirring…':'streaks reach grid size');$('cslide').value=Math.round(f*1000)}
let t=0,run=null;const step=()=>{t=Math.min(1,t+0.004);draw(t);if(t<1)run=requestAnimationFrame(step);else{run=null;$('cplay').textContent='↺ replay'}};
$('cplay').onclick=()=>{if(run){cancelAnimationFrame(run);run=null;$('cplay').textContent='▶ play'}else{if(t>=1)t=0;$('cplay').textContent='❚❚ pause';run=requestAnimationFrame(step)}};
$('cslide').oninput=e=>{if(run){cancelAnimationFrame(run);run=null;$('cplay').textContent='▶ play'}t=e.target.value/1000;draw(t)};
draw(0)})();</script></div>'''


CSS += """.mk-zoombox{fill:none;stroke:var(--fg);stroke-width:1.5;stroke-dasharray:3 2}.mk-zcell{fill:none;stroke:var(--fg);stroke-width:2}
.mk-varr2{stroke:var(--cv);stroke-width:4}.mk-vp{fill:var(--card);stroke:var(--fg);stroke-width:1.5}.mk-up{fill:var(--fg);stroke:var(--card);stroke-width:2}.mk-barok{fill:var(--ok)}.mk-barlost{fill:var(--gold)}
.cctl{display:flex;gap:10px;align-items:center;margin-top:6px}.cctl button{font:600 .85rem system-ui,sans-serif;padding:4px 12px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}.cctl input{flex:1}
"""

CSS += ".cdet{margin-top:.5em;font:.82rem/1.45 system-ui,sans-serif}.cdet summary{cursor:pointer;color:var(--acc);font-weight:600}.cdet ul{margin:.4em 0 0 1.1em;padding:0}"
