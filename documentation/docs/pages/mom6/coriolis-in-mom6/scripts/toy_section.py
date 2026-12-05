"""HTML for the "worked example with the model's own numbers" section.

Every number shown is read from the toy runs (found through paths.toy) or the
initial thickness file; nothing is typed by hand. The hand formulas are imported
from check_toy.py, the same code that does check 2b.
"""
import pathlib, sys
import numpy as np
import netCDF4

L = pathlib.Path(__file__).resolve().parents[1]
import check_toy as ct  # noqa: E402

import paths  # noqa: E402
RUNS = None  # toy runs are found with paths.toy(scheme)
I, j = ct.POINT
SCHEMES = ["SADOURNY75_ENERGY", "SADOURNY75_ENSTRO", "ARAKAWA_HSU90", "ARAKAWA_LAMB81",
           "ARAKAWA_LAMB_BLEND", "ROBUST_ENSTRO", "WENOVI3RD_PV_ENSTRO", "WENOVI5TH_PV_ENSTRO", "WENOVI7TH_PV_ENSTRO"]
WENO_N = {"WENOVI3RD_PV_ENSTRO": 2, "WENOVI5TH_PV_ENSTRO": 3, "WENOVI7TH_PV_ENSTRO": 4}
Q = 1e-7  # display unit for q [m-1 s-1]

def at(A, dj, di):  # value at (j+dj, i+di) for the worked u-point, 1-based (I, j)
    return A[(j - 1 + dj) % 8, (I - 1 + di) % 8]

def data(s):
    x = ct.load(paths.toy(s)); ct.prepare(s, paths.toy(s), x)
    q, vh, uh = x["PV"], x["vh"] / ct.DX, x["uh"] / ct.DX   # transports per metre: v*h [m2 s-1]
    d = dict(qN=at(q, 0, 0), qS=at(q, -1, 0), qW=at(q, 0, -1), qE=at(q, 0, 1),
             qSW=at(q, -1, -1), qSE=at(q, -1, 1),
             vW=at(vh, 0, 0), vE=at(vh, 0, 1), vWs=at(vh, -1, 0), vEs=at(vh, -1, 1),
             model=(at(x["CAu"], 0, 0) - at(x["gKEu"], 0, 0)), gKEu=at(x["gKEu"], 0, 0))
    h = ct.hand(s, x["PV"], x["vh"], x["uh"])
    d["hand"] = None if h is None else at(h, 0, 0)
    if h is not None:
        cor = x["CAu"] - x["gKEu"]
        d["maxerr"] = float((np.abs(h - cor) / np.abs(cor).max()).max())
    if s in WENO_N:                                    # the rebuilt q and thickness at the worked point
        n = WENO_N[s]; S = ct.S; av = ct.F0 + x["RV"]; hq = av / x["PV"]; vhx = x["vh"]
        vu = 0.25 / ct.DX * ((S(vhx, 0, 1) + vhx) + (S(vhx, -1, 0) + S(vhx, -1, 1)))
        qu = ct.weno(n, [S(av, m, 0) for m in range(-n, n)], [S(hq, m, 0) for m in range(-n, n)], vu)
        d.update(q_u=at(qu, 0, 0), h_u=ct.F0 / at(qu, 0, 0), v_u=at(vu, 0, 0),
                 hqS=at(hq, -1, 0), hqN=at(hq, 0, 0), ncorner=2 * n)
    if s == "ARAKAWA_LAMB81":
        ep = lambda di: ((at(q, 0, di) - at(q, -1, di - 1)) + (at(q, 0, di - 1) - at(q, -1, di))) / 24
        d["extra"] = (ep(0) * at(uh, 0, -1) - ep(1) * at(uh, 0, 1))
    return d

def f(x, n=3): return f"{x:.{n}f}"

BRANCH = {"SADOURNY75_ENERGY": "toy-energy", "SADOURNY75_ENSTRO": "toy-enstro", "ARAKAWA_HSU90": "toy-ah90",
          "ARAKAWA_LAMB81": "toy-al81", "ARAKAWA_LAMB_BLEND": "toy-alblend", "ROBUST_ENSTRO": "toy-robust"}

def svg(d, h0):
    """Stencil around u-point (I=4, j=4): cells i=3..6, j=3..5, filled by initial h.
    Emphasis on what SADOURNY75_* use (two corners, four transports); neighbours muted."""
    c, x0, y0 = 90, 46, 28                       # cell size; top-left of cell (i=3, j=5)
    X = lambda i: x0 + (i - 3) * c               # west edge of cell i
    Y = lambda jj: y0 + (5 - jj) * c             # north edge of cell jj
    W, H = x0 + 24 + 4 * c, 2 * y0 + 3 * c + 8
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" class="stencil" aria-label="Grid around the worked u-point. '
         'Thickness 1200 m south-west, 800 m south-east, 600 m north-west, 400 m north-east. '
         f'Corner PV {d["qN"]/Q:.3f} north and {d["qS"]/Q:.3f} south of the u-point; transports '
         f'{d["vW"]:.0f} and {d["vE"]:.0f} on the north faces, {d["vWs"]:.0f} and {d["vEs"]:.0f} on the south faces.">',
         '<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" '
         'orient="auto"><path class="ahp" d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    tone = {1200: "h1", 800: "h2", 600: "h3", 400: "h4"}
    for jj in (5, 4, 3):
        for i in (3, 4, 5, 6):
            o.append(f'<rect class="{tone[int(h0[jj-1, i-1])]}" x="{X(i)}" y="{Y(jj)}" width="{c}" height="{c}"/>')
    # one chip per thickness block, in the outer cells away from the stencil
    for (i, jj, anchor) in ((3, 3, "start"), (6, 3, "end"), (3, 5, "start"), (6, 5, "end")):
        hv = h0[jj-1, i-1]; tx = X(i) + 8 if anchor == "start" else X(i) + c - 8
        ty = Y(jj) + c - 12 if jj == 3 else Y(jj) + 22
        wch = 62; rx = tx if anchor == "start" else tx - wch
        o.append(f'<rect class="chip" x="{rx-4}" y="{ty-15}" width="{wch+8}" height="21" rx="4"/>')
        o.append(f'<text class="cl" x="{rx + wch/2}" y="{ty}" text-anchor="middle">{hv:.0f} m</text>')
    # neighbouring corners (Arakawa schemes only): muted
    for (Ic, Jc, k) in ((3, 4, "qW"), (5, 4, "qE"), (3, 3, "qSW"), (5, 3, "qSE")):
        cx, cy = X(Ic) + c, Y(Jc)
        o.append(f'<circle class="qn" cx="{cx}" cy="{cy}" r="4.5"/>')
        o.append(f'<text class="qs" x="{cx}" y="{cy-10}" text-anchor="middle">{d[k]/Q:.3f}</text>')
    # transports vh(i,J)/dx, arrows centred on the face
    for (i, Jv, k) in ((4, 4, "vW"), (5, 4, "vE"), (4, 3, "vWs"), (5, 3, "vEs")):
        vx, vy = X(i) + c / 2, Y(Jv)
        o.append(f'<line class="va" x1="{vx}" y1="{vy+20}" x2="{vx}" y2="{vy-20}" marker-end="url(#ah)"/>')
        o.append(f'<text class="vl" x="{vx+8}" y="{vy+17}">{d[k]:.0f}</text>')
    # the two corners the Sadourny schemes use
    for (Jc, k) in ((4, "qN"), (3, "qS")):
        cx, cy = X(4) + c, Y(Jc)
        o.append(f'<circle class="qm" cx="{cx}" cy="{cy}" r="7"/>')
        o.append(f'<text class="ql" x="{cx}" y="{cy-13}" text-anchor="middle">{d[k]/Q:.3f}</text>')
    for i in (3, 4, 5, 6):
        o.append(f'<text class="qs" x="{X(i)+c/2}" y="{Y(3)+c+22}" text-anchor="middle">i = {i}</text>')
    for jj in (3, 4, 5):
        o.append(f'<text class="qs" x="{x0-6}" y="{Y(jj)+c/2+4}" text-anchor="end">j = {jj}</text>')
    ux, uy = X(4) + c, Y(4) + c / 2
    o.append(f'<rect class="um" x="{ux-6}" y="{uy-6}" width="12" height="12"/>')
    o.append(f'<text class="ul" x="{ux+11}" y="{uy+5}">u</text>')
    o.append("</svg>")
    return "".join(o)

LEGEND = """<div class="legend">
<span><i class="sw qm"></i>q at the two corners beside the u-point (10⁻⁷ m⁻¹ s⁻¹)</span>
<span><i class="sw qn"></i>neighbouring corners, used only by the Arakawa schemes</span>
<span><i class="sw va"></i>northward transport through a cell face: \\(v\\) × the layer thickness at that face, in m² s⁻¹ (e.g. 0.1 m/s × 900 m = 90, where 900 m is the mean of the 1200 m and 600 m cells either side)</span>
<span><i class="sw um"></i>the u-point, <code>CAu(I=4, j=4)</code></span>
<span>cell colours: layer thickness, as in the colour bar above</span>
</div>"""

QOFF = {(0, 0): "qN", (0, -1): "qS", (-1, 0): "qW", (1, 0): "qE", (-1, -1): "qSW", (1, -1): "qSE"}
VOFF = {(0, 0): "vW", (1, 0): "vE", (0, -1): "vWs", (1, -1): "vEs"}
PANEL_SCHEMES = ["SADOURNY75_ENERGY", "SADOURNY75_ENSTRO", "ARAKAWA_HSU90", "ARAKAWA_LAMB81"]


def start_box(h0):
    """Starting state of the tiny ocean as a schematic (Chris's comments, 18 Nov): all 8 x 8 cells coloured by thickness,
    a discrete colour bar, the uniform velocity, f and the grid facts. Thickness read from the model's h_ic.nc."""
    c, gx, gy = 34, 58, 44                     # cell size, top-left of the grid
    X = lambda i: gx + (i - 1) * c             # west edge of cell i
    Y = lambda j: gy + (8 - j) * c             # north edge of cell j
    tone = {1200: "h1", 800: "h2", 600: "h3", 400: "h4"}
    o = ['<defs><marker id="stah" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="4" markerHeight="4" orient="auto">'
         '<path class="ahp" d="M0,0 L10,5 L0,10 z"/></marker>'
         '<marker id="stah2" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.5" markerHeight="3.5" orient="auto">'
         '<path class="ahp" d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    for j in range(1, 9):
        for i in range(1, 9):
            o.append(f'<rect class="{tone[int(h0[j-1, i-1])]}" x="{X(i)}" y="{Y(j)}" width="{c}" height="{c}"/>')
    for k in range(1, 8):                      # light cell lines
        o.append(f'<line class="st-cell" x1="{X(k+1)}" y1="{gy}" x2="{X(k+1)}" y2="{gy+8*c}"/>'
                 f'<line class="st-cell" x1="{gx}" y1="{Y(k)}" x2="{gx+8*c}" y2="{Y(k)}"/>')
    o.append(f'<rect class="st-edge" x="{gx}" y="{gy}" width="{8*c}" height="{8*c}"/>')
    for k in range(1, 9):
        o.append(f'<text class="mk-t" x="{X(k)+c/2}" y="{gy+8*c+15}" text-anchor="middle">{k}</text>'
                 f'<text class="mk-t" x="{gx-8}" y="{Y(k)+c/2+4}" text-anchor="end">{k}</text>')
    o.append(f'<text class="mk-t" x="{gx+4*c}" y="{gy+8*c+31}" text-anchor="middle">i (west → east)</text>'
             f'<text class="mk-t" transform="translate({gx-26},{gy+4*c}) rotate(-90)" text-anchor="middle">j (south → north)</text>')
    # wrap-round marks on the edges
    o.append(f'<text class="mk-t" x="{gx+8*c}" y="{gy-20}" text-anchor="end">wraps round east–west and north–south</text>')
    # worked u-point: east face of cell (4, 4)
    ux, uy = X(5), Y(4) + c / 2
    o.append(f'<rect class="um" x="{ux-5}" y="{uy-5}" width="10" height="10"/>')
    # the block enlarged in the next figure: i = 3..6, j = 3..5
    o.append(f'<rect class="st-zoom" x="{X(3)-2}" y="{Y(5)-2}" width="{4*c+4}" height="{3*c+4}" rx="3"/>'
             f'<text class="st-zl" x="{X(3)+2}" y="{Y(2)+14}">the two-orders example</text>')
    # discrete colour bar
    bx, by, bw, bh = 378, 52, 26, 30
    o.append(f'<text class="mk-h" x="{bx}" y="{by-12}">layer thickness (m)</text>')
    for k, hv in enumerate((1200, 800, 600, 400)):
        o.append(f'<rect class="{tone[hv]}" x="{bx}" y="{by+k*bh}" width="{bw}" height="{bh}"/>'
                 f'<text class="st-l" x="{bx+bw+8}" y="{by+k*bh+bh/2+5}">{hv}</text>')
    o.append(f'<rect class="st-edge" x="{bx}" y="{by}" width="{bw}" height="{4*bh}"/>')
    o.append(f'<text class="mk-t" x="{bx}" y="{by+4*bh+16}">sea floor at the same depth,</text>'
             f'<text class="mk-t" x="{bx}" y="{by+4*bh+30}">so the surface is flat</text>')
    # the velocity: one bold northward arrow
    ax_, a0, a1 = 545, by + 4 * bh - 4, by + 4
    o.append(f'<line class="st-v" x1="{ax_}" y1="{a0}" x2="{ax_}" y2="{a1}" marker-end="url(#stah)"/>'
             f'<text class="st-l st-vl" x="{ax_+12}" y="{(a0+a1)/2-4}">v = 0.1 m/s</text>'
             f'<text class="st-l" x="{ax_+12}" y="{(a0+a1)/2+16}">u = 0</text>'
             f'<text class="mk-t" x="{ax_+12}" y="{(a0+a1)/2+34}">everywhere</text>')
    # northward transport v*h through every north face, from the model's own output (same blue as the next figure);
    # small arrow on each face, one face of each value labelled, plus the four faces beside the worked u-point
    vh = np.asarray(ct.load(paths.toy("SADOURNY75_ENERGY"))["vh"]) / ct.DX          # [J, i], J = north face of row j
    lab = {(2, 1), (2, 6), (2, 8), (7, 1), (7, 6), (7, 8), (4, 3), (5, 3), (4, 4), (5, 4)}
    for j in range(1, 9):
        for i in range(1, 9):
            fx, fyy = X(i) + c / 2, Y(j)
            L = 26 * vh[j-1, i-1] / vh.max()          # arrow length proportional to transport (largest = 26 px)
            o.append(f'<line class="st-va" x1="{fx}" y1="{fyy+L/2}" x2="{fx}" y2="{fyy-L/2}" marker-end="url(#stah2)"/>')
            if (i, j) in lab:
                o.append(f'<text class="st-tv" x="{fx+4}" y="{fyy+4}">{vh[j-1, i-1]:.0f}</text>')
    # f and grid facts
    fy = by + 4 * bh + 62
    for k, t in enumerate(("f = 10⁻⁴ s⁻¹ everywhere (no β)", "cells 10 km × 10 km, one layer",
                           "one time step of 1 s")):
        o.append(f'<text class="{"st-l" if k == 0 else "mk-t"}" x="{bx}" y="{fy+k*20}">{t}</text>')
    o.append(f'<line class="st-lead" x1="{ux+6}" y1="{uy}" x2="{bx-10}" y2="{fy+58}"/>'
             f'<text class="mk-t" x="{bx}" y="{fy+62}">■ the worked u-point:</text>'
             f'<text class="mk-t" x="{bx}" y="{fy+77}">east face of cell (4, 4)</text>')
    W, H = 680, gy + 8 * c + 42
    svg = (f'<svg viewBox="0 0 {W} {H}" class="mk st-svg" role="img" aria-label="Starting state of the tiny ocean: an 8 by 8 '
           'grid of 10 km cells; layer thickness 1200 m in the south-west quarter, 800 m south-east, 600 m north-west, 400 m '
           'north-east; uniform northward flow v = 0.1 m/s with u = 0; f = 1e-4 per second everywhere.">' + "".join(o) + "</svg>")
    css = ("<style>.st-svg{max-width:680px}.st-cell{stroke:var(--card);stroke-width:1;opacity:.55}"
           ".st-edge{fill:none;stroke:var(--mut);stroke-width:1}.st-l{fill:var(--fg);font-size:14px;font-weight:600}"
           ".st-v{stroke:var(--acc);stroke-width:5}.st-vl{fill:var(--acc)}"
           ".st-lead{stroke:var(--mut);stroke-width:1;stroke-dasharray:3 3}"
           ".st-svg .ahp{fill:var(--acc)}.st-vp{fill:var(--card);stroke:var(--fg);stroke-width:1}.st-va{stroke:var(--acc);stroke-width:1.6}"
           ".st-tv{fill:var(--acc);font-size:10.5px;font-weight:700;paint-order:stroke;stroke:var(--card);stroke-width:3px}"
           ".st-zoom{fill:none;stroke:var(--fg);stroke-width:2;stroke-dasharray:6 4}"
           ".st-zl{fill:var(--fg);font-size:12px;font-weight:600;paint-order:stroke;stroke:var(--card);stroke-width:4px}</style>")
    return (f'<div class="fig figsvg"><div class="mockbadge realbadge">Starting state · read from the model\'s input file</div>'
            f'{css}{svg}'
            '<p class="mockcap">Everything the model is given. The flow is uniform, so \\(\\zeta = 0\\) and \\(q\\) at each corner is '
            '\\(f\\) over the mean of the four surrounding thicknesses: 750 m at the worked point\'s north corner, 1000 m at its south '
            'corner. Blue arrows: the northward transport \\(v h\\) through each face (m² s⁻¹), with \\(h\\) the mean of the two '
            'cells either side (e.g. 0.1 m/s × 900 m = 90); arrow length is proportional to it, since \\(v\\) is 0.1 m/s everywhere. '
            'One face of each value is labelled, plus the four beside the worked point.</p>'
            '<p class="src">Thickness written by <code>input/make_inputs.py</code> (toy-8x8 branch of mom6-coriolis-configs) and read back here from the model\'s input file '
            '<code>h_ic.nc</code>; the sea-floor file holds the same array. Velocity and \\(f\\) are set in <code>MOM_override</code> '
            '(<code>VELOCITY_CONFIG = "uniform"</code>, <code>INITIAL_V_CONST = 0.1</code>, <code>F_0 = 1.0E-04</code>, '
            '<code>BETA = 0.0</code>). Drawn by <code>scripts/toy_section.py</code>.</p></div>')


def schemes_block(bd, figures, path=str(paths.DATA / "schemes.json")):
    """Key, the four share panels with the toy's numbers on them, and a table rebuilding
    each scheme's toy total from all four transports using the measured shares."""
    import json, re
    from fractions import Fraction as Fr
    W = json.load(open(path))["weights"]
    toys, rows = {}, []
    for s in PANEL_SCHEMES:
        d = data(s); x = ct.load(paths.toy(s))
        uh = {(-1, 0): at(x["uh"], 0, -1) / ct.DX, (1, 0): at(x["uh"], 0, 1) / ct.DX}
        toys[s] = {"q": {k: d[v] / Q for k, v in QOFF.items()}, "vh": {k: d[v] for k, v in VOFF.items()}}
        eff = {k: 0.0 for k in VOFF}; effu = {k: 0.0 for k in uh}
        for key, f in W[s].items():
            mm = re.match(r"(vh|uh)\((-?\d),(-?\d)\)\*q\((-?\d),(-?\d)\)", key)
            T, t_ = mm[1], (int(mm[2]), int(mm[3])); qk = (int(mm[4]), int(mm[5]))
            (eff if T == "vh" else effu)[t_] += float(Fr(f)) * d[QOFF[qk]]
        total = sum(eff[k] * d[VOFF[k]] for k in VOFF) + sum(effu[k] * uh[k] for k in uh)
        assert abs(total - d["hand"]) <= 1e-9 * abs(d["hand"]), (s, total, d["hand"])   # same number as the toy table
        cells = "".join(f'<td class="n">{eff[k]/Q:.3f} × {d[VOFF[k]]:.0f} = {eff[k]*d[VOFF[k]]/Q:.1f}</td>'
                        for k in ((0, 0), (1, 0), (0, -1), (1, -1)))
        ucell = (f'{sum(effu[k]*uh[k] for k in uh)/Q:+.1e}' if s == "ARAKAWA_LAMB81" else "–")
        rows.append(f'<tr><td><code>{s}</code></td>{cells}<td class="n">{ucell}</td><td class="n"><b>{total/Q:.1f}</b></td></tr>')
    key = """<div class="fkey">
<span><i class="sw cvk"></i>the one transport this panel follows, <code>vh(i+1,J)</code>: the 60 in the toy</span>
<span><i class="sw cgk"></i>the other three transports (mirror images)</span>
<span><i class="sw qdk"></i>a corner whose q multiplies it; the gold fraction is its share</span>
<span><i class="sw qek"></i>a corner it ignores</span>
<span>small grey numbers: the toy's q at each corner (10⁻⁷ m⁻¹ s⁻¹)</span></div>"""
    table = f"""<p>Each panel follows one transport. Do the same for all four and add them up, and you get each scheme's number in the toy table above. Each cell is effective \\(q\\) × transport = contribution, in the same units as before (10⁻⁷ m s⁻²).</p>
<div class="tw"><table class="toy"><tr><th>Scheme</th><th><code>vh(i,J)</code></th><th><code>vh(i+1,J)</code></th><th><code>vh(i,J-1)</code></th><th><code>vh(i+1,J-1)</code></th><th>Arakawa–Lamb <code>uh</code> term</th><th>Total</th></tr>{"".join(rows)}</table></div>
<p class="src">Shares from <code>schemes.json</code> (measured from the source text, check 2a); \\(q\\) and transports from each scheme's own toy run. The build stops unless every total equals the hand result in the toy table to rounding. {bd(48,'R2')}</p>"""
    return key + figures.schemes(path, toys) + table

def extra_rows(D, gh):
    """Hand-calculation text for ROBUST_ENSTRO and the three WENO schemes (added 3 Dec 2026)."""
    out = {"ROBUST_ENSTRO": 'mean of the two corner \\(f+\\zeta\\) times the summed transports, divided by the sum of four '
           'effective thicknesses (each one a transport divided by its velocity, kept between the two neighbouring '
           'thicknesses), ' + gh("C", 729, 751) + '. The model uses the thickness and velocity from the middle of the step, '
           'which the run does not save; estimated as the mean of the start and the end of the step, the hand value agrees '
           f'to {D["ROBUST_ENSTRO"]["maxerr"]:.0e} at all 64 u-points. = <b>{D["ROBUST_ENSTRO"]["hand"] / Q:.1f}</b>'}
    for s in WENO_N:
        d = D[s]
        out[s] = (f'\\(f+\\zeta\\) and the corner thickness are each rebuilt at the u-point from the {d["ncorner"]} corners on its '
                  f'north–south line, leaning towards the side the flow comes from (here south), with weights that avoid rough '
                  f'stretches; the rebuilt thickness is kept between its two neighbours ({d["hqS"]:.0f} and {d["hqN"]:.0f} m). '
                  f'Here it is {d["h_u"]:.1f} m, so q = {d["q_u"] / Q:.3f}, times the same mean transport as ENSTRO, '
                  f'{d["v_u"]:.1f}, = <b>{d["hand"] / Q:.1f}</b>')
    return out

def build(bd, gh):
    D = {s: data(s) for s in SCHEMES}
    with netCDF4.Dataset(paths.TOY_INPUT / "h_ic.nc") as nc:
        h0 = np.array(nc["h"][0], dtype=float)
    e = D["SADOURNY75_ENERGY"]
    n = lambda k: f(e[k] / Q)          # q shown in 1e-7
    t = lambda k: f"{e[k]:.0f}"        # transports per metre
    rows = []
    def row(s, arith, badge):
        d = D[s]
        hand = "–" if d["hand"] is None else f'{d["hand"]/1e-5:.9f}'
        diff = f'{d["maxerr"]:.0e}' + (" (estimated inputs)" if s == "ROBUST_ENSTRO" else "")
        rows.append(f'<tr><td><code>{s}</code></td><td class="ar">{arith}</td><td class="n">{hand}</td>'
                    f'<td class="n">{d["model"]/1e-5:.9f}</td><td class="n">{diff}</td><td>{badge}</td></tr>')
    en = D["SADOURNY75_ENERGY"]; es = D["SADOURNY75_ENSTRO"]
    row("SADOURNY75_ENERGY",
        f'¼ × ({n("qN")} × ({t("vW")} + {t("vE")}) + {n("qS")} × ({t("vWs")} + {t("vEs")})) = '
        f'<b>{0.25*(en["qN"]*(en["vW"]+en["vE"])+en["qS"]*(en["vWs"]+en["vEs"]))/Q:.1f}</b>', bd(48, 'R2'))
    row("SADOURNY75_ENSTRO",
        f'⅛ × ({n("qN")} + {n("qS")}) × ({t("vW")} + {t("vE")} + {t("vWs")} + {t("vEs")}) = '
        f'<b>{0.125*(es["qN"]+es["qS"])*(es["vW"]+es["vE"]+es["vWs"]+es["vEs"])/Q:.1f}</b>', bd(48, 'R2'))
    ah = D["ARAKAWA_HSU90"]
    a = (ah["qN"]+ah["qE"]+ah["qS"])/12; b_ = (ah["qN"]+ah["qW"]+ah["qS"])/12
    c = (ah["qN"]+ah["qSW"]+ah["qS"])/12; d_ = (ah["qN"]+ah["qSE"]+ah["qS"])/12
    row("ARAKAWA_HSU90",
        f'a·{t("vE")} + b·{t("vW")} + c·{t("vWs")} + d·{t("vEs")}, with a = {a/Q:.4f}, b = {b_/Q:.4f}, '
        f'c = {c/Q:.4f}, d = {d_/Q:.4f} (each one twelfth of three corner q values) = '
        f'<b>{(a*ah["vE"]+b_*ah["vW"]+c*ah["vWs"]+d_*ah["vEs"])/Q:.1f}</b>', bd(48, 'R2'))
    al = D["ARAKAWA_LAMB81"]
    row("ARAKAWA_LAMB81",
        f'four corners per transport with shares 2/24 and 1/24, plus a term from the neighbouring '
        f'east-west transports, here only {abs(al["extra"])/Q:.1e} = <b>{al["hand"]/Q:.1f}</b>', bd(48, 'R2'))
    row("ARAKAWA_LAMB_BLEND", 'blends Arakawa–Lamb, Arakawa–Hsu and Sadourny energy, with weights set by how much the thickness '
        'changes around each cell (' + gh("C", 585, 618) + '). Here no cell\'s thickness ratio exceeds 3:1, so the weights '
        'pick pure Arakawa–Lamb everywhere and the result equals it exactly', bd(48, 'R2'))
    for s, a in extra_rows(D, gh).items():
        row(s, a, bd(50, 'R2') if s == "ROBUST_ENSTRO" else bd(48, 'R2'))
    sym = [("q(I,J)", "PV at the corner north of the u-point: (f + ζ) divided by the area-weighted mean thickness of the four cells around the corner, "+gh("C",525,532), n("qN")),
           ("q(I,J-1)", "PV at the corner south of it", n("qS")),
           ("q(I±1,J), q(I±1,J-1)", "neighbouring corners, used only by the Arakawa schemes",
            f'{n("qW")}, {n("qE")}; {n("qSW")}, {n("qSE")}'),
           ("vh(i,J), vh(i+1,J)", "northward volume transport v·h·dx through the north faces of the cells west and east of the u-point, "+gh("C",148),
            f'{t("vW")}, {t("vE")}'),
           ("vh(i,J-1), vh(i+1,J-1)", "the same through their south faces", f'{t("vWs")}, {t("vEs")}'),
           ("G%IdxCu(I,j)", "1 / grid spacing at the u-point, "+gh("G",99), "1 / 10 km"),
           ("CAu − gKEu", "the Coriolis part of the u-acceleration (CAu also holds the kinetic-energy gradient, which is about "
            f'{abs(e["gKEu"]):.0e} m s⁻² here)', "see table")]
    symrows = "".join(f'<tr><td><code>{a}</code></td><td>{b}</td><td class="n">{v}</td></tr>' for a, b, v in sym)
    return f'''
<h3>Running the schemes in MOM6: a tiny ocean, one step</h3>
<p>To see the two ways of combining corners at work, here is the calculation with numbers the model produced itself. We ran the released ACCESS-OM3 build of MOM6 on Gadi for a single one-second step on a tiny ocean, once per scheme, and saved \\(q\\), the transports and the Coriolis acceleration at the moment the model used them.</p>
<style>.sh{{font:600 1rem Roboto,system-ui,sans-serif;color:var(--fg);margin:1.4em 0 .3em}}</style><h4 class="sh" id="toy-setup">The set-up</h4>
<p><b>The tiny ocean.</b> 8 × 8 cells of 10 km, wrapping round in both directions, one layer, \\(f = 10^{{-4}}\\,\\mathrm{{s^{{-1}}}}\\) everywhere. Everything flows north at 0.1 m/s. The layer is 1200 m thick in the south-west, 800 m in the south-east, 600 m in the north-west and 400 m in the north-east. The sea floor follows the layer, so the sea surface is flat and no pressure force acts. So the thickness changes in both directions, by a different amount in each place: going east multiplies it by ⅔, going north halves it. The north–south change is what separates the two Sadourny schemes: the corners above and below the \\(u\\)-point get different \\(q\\), and the transports beside them differ. The east–west change matters only for the Arakawa schemes, which also use the corners to the east and west.</p>
{start_box(h0)}
<h4 class="sh" id="toy-orders">One <i>u</i>-point, two orders</h4>
<p>The <a href="#toyanim">two-orders example</a> in the section on the two simplest schemes was exactly this calculation. Its six numbers are what the model saved at the worked <i>u</i>-point, inside the dashed box above: left from the run with <code>SADOURNY75_ENERGY</code>, right from the run with <code>SADOURNY75_ENSTRO</code>.</p>
<!--ANIM-->{__import__("toy_anim").anim(h0)}<!--/ANIM-->
<p class="src">Both panels of the example are drawn from model output (left: the <code>toy-energy</code> run, right: <code>toy-enstro</code>); thickness from the input file. The \\(u\\)-point is on the east face of cell \\(i = 4\\). {bd(49,'R2')}</p>
<h4 class="sh" id="toy-check">Checking the hand calculation against the model</h4><p>The numbers in the <a href="#toyanim">two-orders example</a> are read from the model. The tables below check the other direction: that the formulas written on this page, applied by hand to those numbers, give the acceleration the compiled model computed. First, what each symbol in the code is, with its value here.</p>
<div class="tw"><table><tr><th>Symbol in the code</th><th>What it is</th><th>Value here</th></tr>{symrows}</table></div>
<p class="src">MOM6's own documentation covers both halves of this table: <a href="https://mom6.readthedocs.io/en/main/api/generated/pages/Horizontal_Indexing.html">Horizontal indexing and memory</a> explains the index convention, and <a href="https://mom6.readthedocs.io/en/main/api/generated/pages/Discrete_Coriolis.html">Discrete Coriolis Term</a> writes out the stencils for each scheme, in the same form as the hand formulas below. Index convention: lower-case <code>i</code>, <code>j</code> count cell centres; upper-case <code>I</code>, <code>J</code> count the faces and corners to the east and north of cell <code>i</code>, <code>j</code>. So <code>q(I,J)</code> sits at the north-east corner of cell \\((i, j)\\). Values of \\(q\\) are in \\(10^{{-7}}\\,\\mathrm{{m^{{-1}}\\,s^{{-1}}}}\\); transports are <code>vh</code> divided by the grid spacing, in \\(\\mathrm{{m^2\\,s^{{-1}}}}\\), which is just \\(v\\) times the thickness at the face.</p>
<p>Multiply a \\(q\\) in those units by a transport and you get an acceleration in \\(10^{{-7}}\\,\\mathrm{{m\\,s^{{-2}}}}\\). The right answer for a uniform ocean would be \\(f v = 10^{{-5}}\\,\\mathrm{{m\\,s^{{-2}}}}\\), which is 100 in these units.</p>
<div class="tw"><table class="toy"><tr><th>Scheme</th><th>By hand, in 10⁻⁷ m s⁻²</th><th>Hand, full precision (10⁻⁵ m s⁻²)</th><th>Model (10⁻⁵ m s⁻²)</th><th>Largest gap over all 64 u-points, as a fraction of the largest value</th><th></th></tr>{"".join(rows)}</table></div>
<h4 class="sh" id="toy-all">Every scheme at every point</h4><p>The worked point is one of 64 <i>u</i>-points. The next figure shows every scheme's answer at all of them, including the three WENO schemes.</p>
{__import__("real").toy_panels()}
<div class="three"><div><b>The maths predicts</b>multiply-then-average gives 100, which is \\(f v\\). That is special to this set-up: each corner's thickness is the average of the thicknesses at its two transports, so each corner's \\(q\\) times its own pair of transports gives twice \\(f\\,v\\): here 1.333 × (90 + 60) = 200 and 1.000 × (120 + 80) = 200, and ¼ × (200 + 200) = 100. Average-then-multiply gives about 102, because it also applies the higher \\(q\\) of the thinner northern corner to the larger southern transports. Arakawa–Hsu lands between the two.</div><div><b>The model does</b>the same, to every digit printed. The table compares the model's number with the hand formula at all 64 \\(u\\)-points, not just this one. {bd(48,'R2')}</div><div><b>The gap tells you</b>the largest difference at any of the 64 points, divided by the largest value of the term, is about \\(10^{{-16}}\\), the size of rounding in double precision. So the formulas described in §3 are what the compiled model computes, for all nine schemes (<code>ROBUST_ENSTRO</code> to 10⁻⁹, because its mid-step inputs have to be estimated; see its row), on a uniform grid without land. The small departures from round numbers (0.999996 rather than 1) are real: the state moves a little during the one-second step, and the hand calculation uses that moved state too.</div></div>
<div class="note"><b>Still to do with this toy.</b> The same state with the safety clamp on (<code>BOUND_CORIOLIS</code>), with the fast solver on (<code>SPLIT</code>, <code>SADOURNY</code>), with a sheared flow so that relative vorticity enters \\(q\\). Each run is a branch made by the ACCESS Experiment Generator from one YAML file (<code>toy-energy</code>, <code>toy-enstro</code>, <code>toy-ah90</code>, <code>toy-al81</code>, <code>toy-alblend</code>, <code>toy-robust</code>, <code>toy-weno3</code>, <code>toy-weno5</code>, <code>toy-weno7</code>), run with Payu.</div>
'''
