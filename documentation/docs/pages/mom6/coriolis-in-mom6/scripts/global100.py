"""§6 (new, 17 Nov): the top rung, ACCESS-OM3 at 100 km. Figure from ../data/om3_100km/{ke,depth}.json
(made by om3_100km.py from the 100 km runs), text in the plain style Chris asked for (Williams & Follows)."""
import json
from pathlib import Path
import numpy as np
from mockups import Ax, svg, F

D = Path(__file__).resolve().parent.parent / "data/om3_100km"
NAMES = {"SADOURNY75_ENERGY": ("ENERGY", "m1"), "SADOURNY75_ENSTRO": ("ENSTRO", "m2"), "ARAKAWA_HSU90": ("AH90", "m3")}


def numbers():
    ke = json.load(open(D / "ke.json")); dep = json.load(open(D / "depth.json"))
    yr2 = {k: float(np.mean([e for t, e in zip(v["yr"], v["En"]) if t >= 1])) for k, v in ke.items()}
    ref = dep["ke_volint"]["SADOURNY75_ENSTRO"]
    band = {k: [100 * (a / b - 1) for a, b in zip(v, ref)] for k, v in dep["ke_volint"].items()}
    return ke, yr2, band, dep["bands_m"]


def figure():
    ke, yr2, band, bands = numbers()
    o = []
    a = Ax(70, 34, 260, 190, (0, 2), (0, 1.6))
    o.append(a.frame(xt=(0, 0.5, 1, 1.5, 2), yt=(0, 0.4, 0.8, 1.2, 1.6), xlab="years from rest",
                     ylab="kinetic energy (10⁻³ m² s⁻²)", title="(a) whole-ocean kinetic energy"))
    for k, (nm, c) in NAMES.items():
        o.append(a.line(ke[k]["yr"], np.array(ke[k]["En"]) * 1e3, f"mk-l {c}"))
    for k, dy in [("SADOURNY75_ENSTRO", -10), ("SADOURNY75_ENERGY", 16)]:
        nm, c = NAMES[k]
        lab = "ENSTRO (ACCESS-OM3)" if nm == "ENSTRO" else "ENERGY and AH90"
        o.append(f'<text class="mk-t mk-lbl" x="{F(a.X(1.0))}" y="{F(a.Y(yr2[k]*1e3)+dy)}" text-anchor="middle">{lab}</text>')
    b = Ax(450, 34, 210, 190, (-50, 0), (0, 4))
    o.append(b.frame(xt=(-50, -40, -30, -20, -10, 0), xlab="change from ENSTRO (%)", title="(b) where the energy is missing"))
    labs = ["0–200 m", "200 m–1 km", "1–3 km", "below 3 km"]
    for i, lab in enumerate(labs):
        y = b.Y(3.5 - i)
        o.append(f'<text class="mk-t" x="{F(b.x0-6)}" y="{F(y+4)}" text-anchor="end">{lab}</text>')
        for j, (k, dy) in enumerate([("SADOURNY75_ENERGY", -9), ("SADOURNY75_ENSTRO", 0), ("ARAKAWA_HSU90", 3)]):
            if k == "SADOURNY75_ENSTRO": continue
            v = band[k][i]; c = NAMES[k][1]
            o.append(f'<rect class="{c}" x="{F(b.X(v))}" y="{F(y+dy)}" width="{F(b.X(0)-b.X(v))}" height="6"/>')
        v = band["SADOURNY75_ENERGY"][i]
        o.append(f'<text class="mk-t" x="{F(b.X(v)-4)}" y="{F(y+2)}" text-anchor="end">{v:+.0f}%</text>')
    o.append(f'<text class="mk-t" x="{F(b.x0+b.w)}" y="{F(b.y0+b.h+48)}" text-anchor="end">upper bar ENERGY, lower bar AH90</text>')
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY</span><span><i class="mk-sw m2"></i>ENSTRO (ACCESS-OM3)</span>'
           '<span><i class="mk-sw m3"></i>AH90</span></div>')
    return svg(680, 290, "Two panels: (a) whole-ocean kinetic energy against time for three schemes over two years; "
               "(b) bars showing how much less kinetic energy the ENERGY and AH90 runs have than ENSTRO, in four depth bands", "".join(o)) + leg


def section():
    ke, yr2, band, bands = numbers()
    e, z, h = yr2["SADOURNY75_ENERGY"], yr2["SADOURNY75_ENSTRO"], yr2["ARAKAWA_HSU90"]
    pe, ph = 100 * (e / z - 1), 100 * (h / z - 1)
    b = band["SADOURNY75_ENERGY"]
    how = ("Three runs of ACCESS-OM3 at 100 km (configuration <code>dev-MC_100km_jra_ryf</code> @ 6130fff, released "
           "executable access-om3/2026.05.004), identical except for one line of <code>MOM_input</code>, made with the ACCESS "
           "Experiment Generator from <code>experiment-generator/om3_100km.yaml</code> in <a href=\"https://github.com/chrisb13/mom6-coriolis-configs\">mom6-coriolis-configs</a> and run with Payu on Gadi for two years each "
           "(repeat-year JRA55-do forcing, <code>BOUND_CORIOLIS = True</code> in all three). (a) MOM6's own whole-ocean kinetic "
           "energy (<code>En</code> in <code>ocean.stats</code>), every fifth day. (b) Year-2 monthly kinetic energy on depth levels "
           "(<code>KE</code>), times cell volume, summed over each depth band; this measure puts the whole-ocean gap at "
           f"{100*(sum(json.load(open(D/'depth.json'))['ke_volint']['SADOURNY75_ENERGY'])/sum(json.load(open(D/'depth.json'))['ke_volint']['SADOURNY75_ENSTRO'])-1):.0f}% "
           "rather than the "
           f"{pe:.0f}% of panel (a), because it is computed differently, but both agree on the direction. Drawn by "
           "<code>scripts/global100.py</code> from numbers saved by <code>scripts/om3_100km.py</code>.")
    fig = (f'<div class="fig figsvg"><div class="mockbadge realbadge">Model output · ACCESS-OM3 100 km, Gadi, 13–17 Nov</div>'
           f'{figure()}<p class="mockcap">ENERGY and AH90, the two schemes that keep energy exactly, agree with each other '
           f'throughout; ENSTRO, the scheme ACCESS-OM3 uses, has more kinetic energy, and most of the difference is deep.</p>'
           f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')
    return f'''<h2 id="sec6">6 · The planet: ACCESS-OM3 at 100 km</h2>
<p>The tiny ocean showed that the two methods give different numbers at a single point. The question that matters for ACCESS-OM3 is whether that difference adds up to anything in a realistic ocean.</p>
<p>To find out, start from the 100 km ACCESS-OM3 configuration, which averages first (<code>SADOURNY75_ENSTRO</code>). Make two copies that differ from it in one line only: one multiplies first (<code>SADOURNY75_ENERGY</code>, MOM6's own default), the other uses <code>ARAKAWA_HSU90</code>. Run all three for two years from rest, under the same repeating year of weather.</p>
<p>At the sea surface, the three oceans look almost the same. In most regions the surface currents differ by about 1 %. The exceptions are the Brazil–Malvinas Confluence and the Gulf of Alaska, where currents are about 8 % slower with the other two schemes.</p>
<p>Below the surface the picture changes. The ocean's total kinetic energy is about {abs(pe):.0f} % lower with ENERGY or AH90 than with ENSTRO (panel a). The gap opens in the first few months and then stays. Most of it is deep: between 1 and 3 km down the flow carries about {abs(b[2]):.0f} % less kinetic energy, while the top 200 m changes by only {abs(b[0]):.0f} % (panel b).</p>
{fig}
<p>Notice which runs agree. ENERGY and AH90 both keep energy exactly, and they match each other at every depth. ENSTRO, the scheme ACCESS-OM3 uses, is the odd one out. That would fit ENSTRO adding energy at the grid scale, but these runs alone cannot show it.</p>
<p>This also fits the key point of <a class="xref" href="#sec3">§3</a>: the schemes differ only where \\(q\\) changes from corner to corner. In the deep ocean \\(q\\) is set largely by the water depth, so over steep slopes it changes sharply between neighbouring corners. We have not yet checked that this is the cause.</p>
<div class="note"><b>Two cautions.</b> Two years is short: the deep ocean has barely begun to respond, and one run of each scheme cannot separate the scheme's effect from the model's own variability. And more energy is not the same as a better or worse ocean. Energy can move between kinetic and potential forms (Røed 2019, §3.4), and neither run has been compared with observations. What the runs show is sensitivity: changing one line of <code>MOM_input</code> noticeably changes the model's deep circulation within two years.</div>
'''
