"""§6 subsection (18 Nov): the same test at 0.25° in ANU-TUB, with a noise member.
Data: ../data/tub025.json, written by tub_bands_by_year.py from the tub-* runs' ocean.stats.nc.
Plain style (Williams & Follows), same figure conventions as global100.py."""
import json
from pathlib import Path
from mockups import Ax, svg, F

J = json.load(open(Path(__file__).resolve().parent.parent / "data/tub025.json"))
LABS = ["0–200 m", "200 m–1 km", "1–3 km", "below 3 km"]


def figure():
    e, n = J["band_pct"]["ENERGY"], J["band_pct"]["ENSTRO+noise"]
    yrs = J["years"]
    o = []
    a = Ax(110, 34, 420, 200, (-8, 8), (0, 4))
    o.append(a.frame(xt=(-8, -6, -4, -2, 0, 2, 4, 6, 8), xlab="change from ENSTRO (%)",
                     title="kinetic energy by depth, model years " + ", ".join(str(y) for y in yrs)))
    o.append(f'<line class="mk-ref" x1="{F(a.X(0))}" y1="{F(a.y0)}" x2="{F(a.X(0))}" y2="{F(a.y0+a.h)}"/>')
    for i, lab in enumerate(LABS):
        y = a.Y(3.5 - i)
        o.append(f'<text class="mk-t" x="{F(a.x0-6)}" y="{F(y+4)}" text-anchor="end">{lab}</text>')
        # noise member: the range it spans over the years, as a shaded band, plus its points
        lo, hi = min(n[i]), max(n[i])
        o.append(f'<rect class="m2" opacity="0.25" x="{F(a.X(lo))}" y="{F(y+3)}" width="{F(max(a.X(hi)-a.X(lo), 2))}" height="12"/>')
        for k, v in enumerate(n[i]):
            o.append(f'<circle class="m2" cx="{F(a.X(v))}" cy="{F(y+9)}" r="3.5"/>')
        groups = []  # merge year labels of dots closer than 0.6 % so they do not overprint
        for k, v in sorted(enumerate(e[i]), key=lambda kv: kv[1]):
            o.append(f'<circle class="m1" cx="{F(a.X(v))}" cy="{F(y-9)}" r="3.5"/>')
            if groups and v - groups[-1][-1][1] < 0.6: groups[-1].append((k, v))
            else: groups.append([(k, v)])
        for g in groups:
            x = sum(v for _, v in g) / len(g)
            o.append(f'<text class="mk-t" x="{F(a.X(x))}" y="{F(y-15)}" text-anchor="middle" font-size="9">'
                     + ",".join(str(yrs[k]) for k, _ in sorted(g)) + '</text>')
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY, one dot per year (year number above)</span>'
           '<span><i class="mk-sw m2"></i>ENSTRO with a tiny temperature nudge: the noise yardstick (shaded = its range)</span></div>')
    return svg(560, 290, "Dot chart: for four depth bands, the percentage change in kinetic energy from the ENSTRO run, "
               "for the ENERGY run and for a copy of ENSTRO started from a slightly nudged temperature, in each of three model years", "".join(o)) + leg


def section():
    import global100
    deep100 = global100.numbers()[2]["SADOURNY75_ENERGY"][3]
    te, tn = J["total"]["ENERGY"], J["total"]["ENSTRO+noise"]
    e, n = J["band_pct"]["ENERGY"], J["band_pct"]["ENSTRO+noise"]
    rng = lambda v: f"{min(v):+.1f} to {max(v):+.1f} %"
    how = ("ANU-TUB, an idealised 0.25° Mercator sector configuration of MOM6 (160 × 800 points, 75 levels; clone at e413708, same grid spacing as the 25 km ACCESS-OM3), "
           "run with the released executable access-om3/2026.05.004, z* coordinate, on Gadi. One spin-up of five years from rest "
           "with ENSTRO, then three branches of three years each: ENSTRO; ENERGY (one <code>#override CORIOLIS_SCHEME</code> line); and ENSTRO "
           "restarted from a temperature field with random noise of 10⁻⁶ °C added (<code>experiment-generator/scripts/perturb_restart.py</code> in <a href=\"https://github.com/chrisb13/mom6-coriolis-configs\">mom6-coriolis-configs</a>, seed 17112026). "
           "Kinetic energy is the yearly mean of MOM6's <code>KE</code> in <code>ocean.stats</code>, summed over the layers whose target "
           "depth falls in each band. Numbers from <code>scripts/tub_bands_by_year.py</code>; drawn by <code>scripts/tub025.py</code>.")
    fig = (f'<div class="fig figsvg"><div class="mockbadge realbadge">Model output · ANU-TUB 0.25°, Gadi, 17–18 Nov</div>'
           f'{figure()}<p class="mockcap">ENERGY dots should be read against the shaded range: the nudged copy shows how far '
           f'two runs with the same scheme drift apart by chance. Only between 200 m and 1 km does ENERGY sit outside that '
           f'range in every year.</p>'
           f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')
    return f'''<h3 id="sec6-tub">The same test with eddies: ANU-TUB at 0.25°</h3>
<p>The 100 km model is too coarse to form eddies of its own. Most of the ocean's kinetic energy is in eddies, so the next question is whether the difference survives once they are resolved. A 0.25° global run costs too much for a quick test, so this one uses ANU-TUB: an idealised ocean in a 40°-wide basin running from 70°S to 70°N, with an Antarctic-like shelf in the south, a channel like Drake Passage, steady winds and surface temperature set by latitude. Its grid is 0.25°, the same as the 25 km ACCESS-OM3.</p>
<p>Eddies bring a complication: they are chaotic. A change too small to matter grows until the eddies are in different places. So before asking whether the scheme matters, we need a yardstick for chance.</p>
<p>The test is the same as at 100 km, with one addition. Spin up ANU-TUB for five years with ENSTRO. Then run three copies for three more years: one unchanged, one switched to ENERGY, and one unchanged except that its temperature is nudged by a millionth of a degree. The nudged copy changes nothing physical. Whatever difference it shows from the unchanged run is chance, and a scheme effect has to be bigger than that to count.</p>
<p>For the ocean as a whole, it is not. Total kinetic energy with ENERGY differs from ENSTRO by {rng(te)} across the three years, and the nudged copy differs by {rng(tn)}. The two are the same size.</p>
<p>By depth, one band stands out (figure). Between 200 m and 1 km, ENERGY has less kinetic energy than ENSTRO in all three years ({", ".join(f"{v:+.1f}" for v in e[1])} %), while the nudged copy stays within {max(abs(v) for v in n[1]):.1f} %. Below 3 km, ENERGY was about {e[3][0]:.0f} % higher in the first two years, but by the third year the difference had gone.</p>
{fig}
<p>So the large deep difference seen at 100 km, where ENERGY had {abs(deep100):.0f} % less kinetic energy below 3 km, does not appear here. What remains is a small loss, a few per cent, at intermediate depths. Two things changed between the tests, though: the grid spacing and the ocean itself. ANU-TUB has simpler coastlines and sea floor than the real ocean, and no sea ice or rivers, so we cannot yet say whether the difference shrank because eddies were resolved or because the basin is simpler.</p>
<div class="note"><b>Cautions.</b> ANU-TUB is a simplified basin, not ACCESS-OM3; a 25 km ACCESS-OM3 test would settle the resolution question directly. There is only one nudged copy, so the yardstick is rough; two or three more would show whether the 200 m–1 km gap is real. The spin-up was short: kinetic energy was still rising when the branches started, so the deep ocean is far from settled. And these runs say nothing about which scheme is closer to the real ocean.</div>
'''
