"""§6 subsection (2 Dec): the Tasman Sea at 1/4°, 1/10° and 1/20° (ACCESS-OM3 regional), with two noise members.
Data: ../data/tasman/<res>.json, written by tasman_compare.py from the tasman_ryf_<res>-* runs.
Plain style (Williams & Follows), same figure conventions as tub025.py: ENERGY m1, ENSTRO and its noise copies m2."""
import json, math
from pathlib import Path
import numpy as np
from mockups import Ax, svg, F

D = Path(__file__).resolve().parent.parent / "data/tasman"
RES = [("4th", "1/4°"), ("10th", "1/10°"), ("20th", "1/20°")]


def load():
    return {r: json.load(open(D / f"{r}.json")) for r, _ in RES if (D / f"{r}.json").exists()}


def pct(J, key):
    """Per year, % change from ENSTRO of a domain-mean quantity, for energy, noise1, noise2."""
    z = np.array(J[key]["enstro"])
    return {m: list(100 * (np.array(J[key][m]) / z - 1)) for m in ("energy", "noise1", "noise2")}


def _lim(vals, step=2):
    v = max(abs(x) for x in vals)
    return step * math.ceil(v / step + 0.25)


def dots(J):
    """Two dot charts, rows = resolution: (a) full-depth kinetic energy, (b) surface eddy kinetic energy."""
    o = []
    for p, (key, title) in enumerate([("En", "(a) kinetic energy, whole depth"), ("eke", "(b) surface eddy kinetic energy")]):
        P = {r: pct(J[r], key) for r in J}
        lim = _lim([v for r in P for m in P[r] for v in P[r][m]])
        a = Ax(70 + p * 330, 34, 250, 180, (-lim, lim), (0, 3))
        tk = [t for t in range(-lim, lim + 1, 2 if lim <= 6 else 4)]
        o.append(a.frame(xt=tk, xlab="change from ENSTRO (%)", title=title))
        o.append(f'<line class="mk-ref" x1="{F(a.X(0))}" y1="{F(a.y0)}" x2="{F(a.X(0))}" y2="{F(a.y0+a.h)}"/>')
        for i, (r, lab) in enumerate((r, l) for r, l in RES if r in J):
            y = a.Y(2.5 - i)
            if p == 0:
                o.append(f'<text class="mk-t" x="{F(a.x0-6)}" y="{F(y+4)}" text-anchor="end">{lab}</text>')
            n = P[r]["noise1"] + P[r]["noise2"]
            lo, hi = min(n), max(n)
            o.append(f'<rect class="m2" opacity="0.25" x="{F(a.X(lo))}" y="{F(y+3)}" width="{F(max(a.X(hi)-a.X(lo), 2))}" height="12"/>')
            for v in n:
                o.append(f'<circle class="m2" cx="{F(a.X(v))}" cy="{F(y+9)}" r="3"/>')
            for v in P[r]["energy"]:
                o.append(f'<circle class="m1" cx="{F(a.X(v))}" cy="{F(y-9)}" r="3"/>')
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY, one dot per year</span>'
           '<span><i class="mk-sw m2"></i>ENSTRO with a tiny temperature nudge (two copies, one dot per copy and year): '
           'the noise yardstick (shaded = its range)</span></div>')
    return svg(680, 270, "Two dot charts, one row per grid spacing (1/4, 1/10, 1/20 degree): the yearly percentage change "
               "from the ENSTRO run of (a) whole-depth kinetic energy and (b) surface eddy kinetic energy, for the ENERGY run "
               "and for two copies of ENSTRO started from a slightly nudged temperature", "".join(o)) + leg


def divergence(J):
    """Daily SSH: RMS difference from ENSTRO against time, one panel per resolution, log scale."""
    o = []
    ny = max(J[r]["rms_ssh"]["day"][-1] for r in J) / 365
    nx = math.ceil(ny)
    for i, (r, lab) in enumerate((r, l) for r, l in RES if r in J):
        S = J[r]["rms_ssh"]; t = np.array(S["day"]) / 365
        a = Ax(60 + i * 210, 34, 170, 170, (0, nx), (-2, 1.3))
        o.append(a.frame(xt=range(0, nx + 1), xlab="years after the branch", title=lab))
        for e, tl in [(-2, "0.01"), (-1, "0.1"), (0, "1"), (1, "10")]:     # log axis: ticks at powers of ten
            y = a.Y(e)
            o.append(f'<line class="mk-grid" x1="{F(a.x0)}" y1="{F(y)}" x2="{F(a.x0+a.w)}" y2="{F(y)}"/>'
                     f'<text class="mk-t" x="{F(a.x0-6)}" y="{F(y+4)}" text-anchor="end">{tl}</text>')
        for k in ("noise1-enstro", "noise2-enstro", "noise1-noise2"):
            o.append(a.line(t, np.log10(np.maximum(S[k], 1e-2)), "mk-l m2", 'stroke-width="1"'))
        o.append(a.line(t, np.log10(np.maximum(S["energy-enstro"], 1e-2)), "mk-l m1", 'stroke-width="2"'))
    o.append(f'<text class="mk-t" transform="translate(18,119) rotate(-90)" text-anchor="middle">SSH difference (cm, RMS)</text>')
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY − ENSTRO</span>'
           '<span><i class="mk-sw m2"></i>pairs of ENSTRO runs that differ only by the nudge</span></div>')
    return svg(680, 250, "Three panels, one per grid spacing: the root-mean-square difference in daily sea surface height "
               "between runs against time on a log scale, for ENERGY against ENSTRO and for pairs of ENSTRO runs that "
               "differ only by a tiny temperature nudge", "".join(o)) + leg


def section():
    J = load()
    how = ("ACCESS-OM3 regional configurations of the Tasman Sea (145–180°E, 48–25°S) at 1/4°, 1/10° and 1/20°, built with "
           "regional-mom6 from GEBCO bathymetry and one year of ACCESS-OM2-01 repeat-year output for the initial and boundary "
           "conditions, forced by JRA55-do RYF9091, physics matched to the 25 km (1/4°) and 8 km (1/10°, 1/20°) ACCESS-OM3 "
           "configurations. Each was spun up for 10 years with ENSTRO; then four branches from the same restart: ENSTRO, ENERGY "
           "(one <code>CORIOLIS_SCHEME</code> line), and two ENSTRO copies with 10⁻⁶ °C noise added to temperature "
           "(<code>perturb_restart.py --ocean-only</code>, seeds 1 and 2). Branch configs, sweep files and the full sequence: "
           "<code>tasman-ryf-*</code> branches and <code>experiment-generator/README-tasman.md</code> in "
           "<a href=\"https://github.com/chrisb13/mom6-coriolis-configs\">mom6-coriolis-configs</a>. (a) yearly mean of "
           "<code>En</code> in <code>ocean.stats</code>; (b) area mean of surface eddy kinetic energy from daily "
           "<code>ssu</code>, <code>ssv</code>, deviations from each year's mean. Numbers from "
           "<code>scripts/tasman_compare.py</code>; drawn by <code>scripts/tasman.py</code>.")
    yrs = sorted({y for r in J for y in J[r]["years"]})
    badge = f"Model output · ACCESS-OM3 Tasman Sea, Gadi, {yrs[0]}–{yrs[-1]}"
    f1 = (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{dots(J)}'
          f'<p class="mockcap">In each row, read the ENERGY dots (upper line) against the shaded range of the nudged copies (lower line). '
          f'Outside that range, the scheme did something chance did not.</p>'
          f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')
    f2 = (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{divergence(J)}'
          f'<p class="mockcap">How fast runs drift apart. A nudge of a millionth of a degree takes years to reach full size at '
          f'1/4°, and months at 1/20°. Once the nudged pairs catch up with ENERGY − ENSTRO, the scheme changes the day-to-day eddy field no more than chance does.</p>'
          f'<details class="cdet"><summary>How this was made</summary><p>Same runs as the figure above. Root-mean-square over '
          f'the domain (area-weighted) of the difference in daily-mean sea surface height, every fifth day. Numbers from '
          f'<code>scripts/tasman_compare.py</code>; drawn by <code>scripts/tasman.py</code>.</p></details></div>')
    return f1 + "\n" + f2
