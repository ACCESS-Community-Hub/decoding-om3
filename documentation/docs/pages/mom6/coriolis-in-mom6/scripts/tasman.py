"""§6 subsection (2 Dec): the Tasman Sea at 1/4°, 1/10° and 1/20° (ACCESS-OM3 regional), with two noise members.
Data: ../data/tasman/<res>.json, written by tasman_compare.py from the tasman_ryf_<res>-* runs.
Plain style (Williams & Follows), same figure conventions as tub025.py: ENERGY m1, ENSTRO and its noise copies m2."""
import json, math
from pathlib import Path
import numpy as np
from mockups import Ax, svg, F

D = Path(__file__).resolve().parent.parent / "data/tasman"
RES = [("4th", "1/4°"), ("10th", "1/10°"), ("20th", "1/20°")]
OTHER = [("lamb81", "ARAKAWA_LAMB81", "m3"), ("weno5", "WENOVI5TH_PV_ENSTRO", "m4")]   # 1/4° only


def load():
    return {r: json.load(open(D / f"{r}.json")) for r, _ in RES if (D / f"{r}.json").exists()}


def pct(J, key):
    """Per year, % change from ENSTRO of a domain-mean quantity, for energy, noise1, noise2."""
    z = np.array(J[key]["enstro"])
    return {m: list(100 * (np.array(J[key][m]) / z - 1)) for m in J[key] if m != "enstro"}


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
        st = 2 if lim <= 6 else 4 if lim <= 12 else 8                      # ticks symmetric about zero
        tk = sorted({s * k for k in range(0, lim + 1, st) for s in (-1, 1)})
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
            ex = [(m, c) for m, _, c in OTHER if m in P[r]]
            for v in P[r]["energy"]:
                o.append(f'<circle class="m1" cx="{F(a.X(v))}" cy="{F(y-(5 if ex else 9))}" r="3"/>')
            for k, (m, c) in enumerate(ex):
                for v in P[r][m]:
                    o.append(f'<circle class="{c}" cx="{F(a.X(v))}" cy="{F(y-13-8*k)}" r="3"/>')
    oth = "".join(f'<span><i class="mk-sw {c}"></i>{n} (1/4° only)</span>' for m, n, c in OTHER if any(m in J[r]["En"] for r in J))
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY, one dot per year</span>' + oth +
           '<span><i class="mk-sw m2"></i>ENSTRO with a tiny temperature nudge (two copies, one dot per copy and year): '
           'the noise yardstick (shaded = its range)</span></div>')
    return svg(680, 270, "Two dot charts, one row per grid spacing (1/4, 1/10, 1/20 degree): the yearly percentage change "
               "from the ENSTRO run of (a) whole-depth kinetic energy and (b) surface eddy kinetic energy, for the ENERGY run "
               "and for two copies of ENSTRO started from a slightly nudged temperature"
               + ("; at 1/4 degree also for the ARAKAWA_LAMB81 and WENOVI5TH_PV_ENSTRO schemes" if oth else ""), "".join(o)) + leg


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
        for m, _, c in OTHER:
            if f"{m}-enstro" in S:
                o.append(a.line(t, np.log10(np.maximum(S[f"{m}-enstro"], 1e-2)), f"mk-l {c}", 'stroke-width="1.5"'))
        o.append(a.line(t, np.log10(np.maximum(S["energy-enstro"], 1e-2)), "mk-l m1", 'stroke-width="2"'))
    o.append(f'<text class="mk-t" transform="translate(18,119) rotate(-90)" text-anchor="middle">SSH difference (cm, RMS)</text>')
    oth = "".join(f'<span><i class="mk-sw {c}"></i>{n} − ENSTRO (1/4° only)</span>' for m, n, c in OTHER
                  if any(f"{m}-enstro" in J[r]["rms_ssh"] for r in J))
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY − ENSTRO</span>' + oth +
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
    spans = {f"{J[r]['years'][0]}–{J[r]['years'][-1]}" for r in J}
    badge = ("Model output · ACCESS-OM3 Tasman Sea, Gadi, " + (spans.pop() if len(spans) == 1 else
             ", ".join(f"{lab} {J[r]['years'][0]}–{J[r]['years'][-1]}" for r, lab in RES if r in J)))
    f1 = (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{dots(J)}'
          f'<p class="mockcap">In each row, read the ENERGY dots (the line just above the shading) against the shaded range of the nudged copies. '
          f'Outside that range, the scheme did something chance did not.</p>'
          f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')
    f2 = (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{divergence(J)}'
          f'<p class="mockcap">How fast runs drift apart. A nudge of a millionth of a degree takes years to reach full size at '
          f'1/4°, and months at 1/20°. Once the nudged pairs catch up with ENERGY − ENSTRO, the scheme changes the day-to-day eddy field no more than chance does.</p>'
          f'<details class="cdet"><summary>How this was made</summary><p>Same runs as the figure above. Root-mean-square over '
          f'the domain (area-weighted) of the difference in daily-mean sea surface height, every fifth day. Numbers from '
          f'<code>scripts/tasman_compare.py</code>; drawn by <code>scripts/tasman.py</code>.</p></details></div>')
    return f1 + "\n" + f2


def numbers(J=None):
    """The numbers the §6 Tasman text quotes, all from ../data/tasman/<res>.json."""
    J = J or load()
    out = {}
    for r, lab in RES:
        if r not in J:
            continue
        d = J[r]; P = pct(d, "En"); E = pct(d, "eke")
        S = d["rms_ssh"]; t = np.array(S["day"])
        e = np.array(S["energy-enstro"])
        ref = float(np.median(e[t >= t[-1] - 365]))                      # energy-enstro level over the last year
        nz = np.mean([S[k] for k in ("noise1-enstro", "noise2-enstro", "noise1-noise2")], 0)
        half = t[np.argmax(nz >= 0.5 * ref)] if (nz >= 0.5 * ref).any() else float("nan")
        out[r] = dict(lab=lab, years=d["years"],
                      en_energy=(min(P["energy"]), max(P["energy"])),
                      en_noise=(min(P["noise1"] + P["noise2"]), max(P["noise1"] + P["noise2"])),
                      eke_energy=(min(E["energy"]), max(E["energy"])),
                      eke_noise=(min(E["noise1"] + E["noise2"]), max(E["noise1"] + E["noise2"])),
                      days_to_half=float(half), ssh_ref_cm=ref,
                      n_years=len(d["years"]),
                      n_below=int(sum(e < min(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))),
                      n_above=int(sum(e > max(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))),
                      n_lower=int(sum(e < 0 for e in P["energy"])),               # below ENSTRO
                      n_lowest=int(sum(e < min(0, a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))))
        for m, _, _ in OTHER:
            if m in P:
                out[r][m] = dict(en=(min(P[m]), max(P[m])), eke=(min(E[m]), max(E[m])),
                                 n_below=int(sum(x < min(a, b) for x, a, b in zip(P[m], P["noise1"], P["noise2"]))),
                                 n_above=int(sum(x > max(a, b) for x, a, b in zip(P[m], P["noise1"], P["noise2"]))),
                                 n_lower=int(sum(x < 0 for x in P[m])))
                if "En_day" in d:                                          # gap after 30 days, % of ENSTRO
                    z = np.array(d["En_day"]["enstro"])
                    out[r][m]["day30"] = float(100 * (d["En_day"][m][30] / z[30] - 1))
                    out[r]["energy_day30"] = float(100 * (d["En_day"]["energy"][30] / z[30] - 1))
    return out


def markdown():
    """The §6 Tasman subsection as it appears in index.md (python tasman.py --markdown)."""
    N = numbers()
    r = lambda a: f"{a[0]:+.1f} to {a[1]:+.1f} %"
    yrs = sorted({y for v in N.values() for y in v["years"]})
    span = f"{yrs[0]}–{yrs[-1]}"
    def when(days):
        return f"about {days/365:.1f} years" if days > 300 else f"about {days/30.4:.0f} months"
    q, t, w = N.get("4th"), N.get("10th"), N.get("20th")
    rows = "\n".join(f"| {v['lab']} | {v['years'][0]}–{v['years'][-1]} | {r(v['en_energy'])} | {r(v['en_noise'])} | "
                     f"{v['n_below']} of {v['n_years']} | {when(v['days_to_half'])} |" for v in N.values())
    longer = [v for v in N.values() if len(v["years"]) > min(len(x["years"]) for x in N.values())]
    nyrs = lambda v: f"{len(v['years'])} years"
    def growth_text():
        if q is None:
            return ""
        s = (f"At 1/4° the nudged copies stay close to ENSTRO for {when(q['days_to_half'])}, so in the first years they "
             f"understate chance. ")
        if len(q["years"]) >= 3 * q["days_to_half"] / 365:
            s += (f"The 1/4° runs were therefore continued to {q['years'][-1]}: well after the copies have drifted apart, "
                  f"ENERGY is still below both of them in {q['n_below']} of {q['n_years']} years. ")
        else:
            s += "The 1/4° runs are being continued to check the result once the copies have drifted apart. "
        if w:
            s += (f"At 1/20° the nudge reaches half its full size within {when(w['days_to_half'])}, so the copies are a fair "
                  f"yardstick for nearly all of its {w['n_years']} years ({w['years'][0]}–{w['years'][-1]}). The 1/20° runs, "
                  f"the most expensive, were not continued beyond {w['years'][-1]}.")
        return s
    def others_text():
        L, W = (q or {}).get("lamb81"), (q or {}).get("weno5")
        if not (L and W and "day30" in L):
            return ""
        return f"""

**Two more schemes at 1/4°.** `ARAKAWA_LAMB81` and `WENOVI5TH_PV_ENSTRO` (both described in [§3](#sec3)) were also run at 1/4°, from the same restart and over the same years, again changing only `CORIOLIS_SCHEME`. Both lose more kinetic energy than ENERGY. Whole-sea kinetic energy changes from ENSTRO's by {r(L['en'])} with LAMB81 and {r(W['en'])} with WENO5 (ENERGY: {r(q['en_energy'])}), below both nudged copies in {'every year' if L['n_below'] == W['n_below'] == q['n_years'] else f"{L['n_below']} and {W['n_below']} of {q['n_years']} years"}. Surface eddy kinetic energy is lower too ({r(L['eke'])} and {r(W['eke'])}), while ENERGY's is, if anything, higher ({r(q['eke_energy'])}, against {r(q['eke_noise'])} for the nudged copies). The gap does not build up slowly. After 30 days it is already {L['day30']:+.0f} % (LAMB81) and {W['day30']:+.0f} % (WENO5), and ENERGY's is {q['energy_day30']:+.0f} %; after that it stays about the same size. So the flow adjusts to each scheme within weeks, as if each scheme simply removes a share of the energy, rather than the circulation slowly drifting into a different state. For WENO5 this is no surprise: it leans upstream, which smooths on purpose. For LAMB81, which is not built to smooth, there is no simple explanation yet. These are single runs in one small region at one grid spacing. They show that the choice of scheme can matter at 1/4°, not which scheme is right."""
    return f"""### A realistic sea at three grid spacings: the Tasman Sea {{ #sec6-tasman }}

ANU-TUB left one question open: does the difference stay small in an ocean with real coastlines and a real sea floor? The Tasman Sea, between Australia and New Zealand, is a good place to look. The East Australian Current runs down its western side, separates from the coast and sheds eddies, and the sea floor has steep slopes and ridges. It is also small enough to run at three grid spacings: 1/4°, 1/10° and 1/20° (about 25, 10 and 5 km).

The model is ACCESS-OM3 cut down to the region (145–180°E, 48–25°S), with the same physics settings as the global 25 km (for 1/4°) and 8 km (for 1/10° and 1/20°) configurations. At its open edges the model is fed currents, temperature and salinity from a higher-resolution global model (ACCESS-OM2-01), and the weather is the same repeating year every year. Each grid spacing was first spun up for 10 years with ENSTRO. Then, from that state, four copies were run from {span.split('–')[0]} (for the years in the table): ENSTRO continued unchanged, ENERGY (only `CORIOLIS_SCHEME` changed: OM3's clamp, `BOUND_CORIOLIS`, stays on, see [§3](#sec3)), and two nudged copies of ENSTRO (the yardstick for chance, made as described in the box above).

The answer depends on the grid spacing (figure). Each year's whole-sea kinetic energy is compared with ENSTRO's in the same year; the table gives the range over the years:

| Grid | Years | ENERGY, change from ENSTRO | Nudged copies, change from ENSTRO | Years with ENERGY below both copies | Time for the nudge to grow to half its full size |
|---|---|---|---|---|---|
{rows}

At 1/4°, ENERGY has less kinetic energy than ENSTRO {'in every year' if q and q['en_energy'][1] < 0 else 'in most years'}, and less than both nudged copies in {q['n_below'] if q else '?'} of {q['n_years'] if q else '?'}: a real effect of the scheme. At 1/10° ENERGY is lower than ENSTRO in {t['n_lower'] if t else '?'} of {t['n_years'] if t else '?'} years and the lowest of the four runs in {t['n_lowest'] if t else '?'} (chance alone would make it the lowest about one year in four), but by no more than the copies themselves spread from year to year: at most a small tendency in the same direction as at 1/4°{'; these runs are being continued to 1919 to settle it' if t and len(t['years']) < 10 else ''}. At 1/20° it is inside the range of chance.

--8<-- "assets/coriolis-in-mom6/18_sec6_model-output-tasman-ke-by-res.html"

How fast the nudge grows matters for reading this (second figure). {growth_text()}

--8<-- "assets/coriolis-in-mom6/19_sec6_model-output-tasman-divergence.html"{others_text()}

So with realistic coastlines and sea floor the scheme does matter at 1/4°, unlike in ANU-TUB at the same grid spacing, and the effect fades as the grid gets finer and the eddies are better resolved.

!!! note "Cautions"

    The region is small and its edges are fixed by another model, which holds the large-scale flow in place; a global run could respond differently. In the global 25 km test below, the same box loses about as much kinetic energy as here, while the ocean as a whole loses much less. Two nudged copies give only a rough yardstick. The runs are short ({', '.join(f"{v['lab']} {nyrs(v)}" for v in N.values())}); the deep ocean has barely begun to respond. Kinetic energy is one number; the global run suggests the loss here is below the surface, but its depth structure is still to be looked at. And none of this says which scheme is closer to the real ocean.
"""


if __name__ == "__main__":
    import sys
    if "--markdown" in sys.argv:
        print(markdown())
    else:
        for k, v in numbers().items():
            print(k, v)
