"""§6 subsection: the global ACCESS-OM3 25 km run, ENERGY against ENSTRO with two noise members.
Data: ../data/om3_25km.json, written by om3_25km_compare.py. Same figure conventions as tasman.py:
ENERGY m1, ENSTRO and its nudged copies m2."""
import json, math
from pathlib import Path
import numpy as np
from mockups import Ax, svg, F

D = Path(__file__).resolve().parent.parent / "data/om3_25km.json"
ROWS = [("En", "kinetic energy, whole depth"), ("ske", "kinetic energy, surface"), ("sshvar", "sea-level variance (eddies)")]


def load():
    return json.load(open(D))


def pct(J, key):
    z = np.array(J[key]["enstro"])
    return {m: list(100 * (np.array(J[key][m]) / z - 1)) for m in ("energy", "noise1", "noise2")}


def figure(J):
    """(a) dot chart, one row per measure; (b) RMS difference in daily SST against time, log scale."""
    o = []
    P = {k: pct(J, k) for k, _ in ROWS}
    v = max(abs(x) for k in P for m in P[k] for x in P[k][m])
    lim = 1 if v < 0.8 else 2 * math.ceil(v / 2 + 0.25)
    step = 0.5 if lim <= 1 else 1 if lim <= 4 else 2
    a = Ax(190, 34, 230, 180, (-lim, lim), (0, 3))
    tk = list(np.arange(-lim, lim + 1e-9, step))
    o.append(a.frame(xt=tk, xlab="change from ENSTRO (%)", title="(a) yearly means", fmt="{:+g}"))
    o.append(f'<line class="mk-ref" x1="{F(a.X(0))}" y1="{F(a.y0)}" x2="{F(a.X(0))}" y2="{F(a.y0+a.h)}"/>')
    for i, (k, lab) in enumerate(ROWS):
        y = a.Y(2.5 - i)
        o.append(f'<text class="mk-t" x="{F(a.x0-6)}" y="{F(y+4)}" text-anchor="end">{lab}</text>')
        n = P[k]["noise1"] + P[k]["noise2"]
        lo, hi = min(n), max(n)
        o.append(f'<rect class="m2" opacity="0.25" x="{F(a.X(lo))}" y="{F(y+3)}" width="{F(max(a.X(hi)-a.X(lo), 2))}" height="12"/>')
        for x in n:
            o.append(f'<circle class="m2" cx="{F(a.X(x))}" cy="{F(y+9)}" r="3"/>')
        for x in P[k]["energy"]:
            o.append(f'<circle class="m1" cx="{F(a.X(x))}" cy="{F(y-9)}" r="3"/>')
    S = J["rms_sst"]; t = np.array(S["day"]) / 365
    nx = max(1, math.ceil(t[-1]))
    b = Ax(500, 34, 160, 180, (0, nx), (-3, 0))
    o.append(b.frame(xt=range(0, nx + 1), xlab="years after the branch", title="(b) runs drifting apart"))
    for e, tl in [(-3, "0.001"), (-2, "0.01"), (-1, "0.1"), (0, "1")]:
        y = b.Y(e)
        o.append(f'<line class="mk-grid" x1="{F(b.x0)}" y1="{F(y)}" x2="{F(b.x0+b.w)}" y2="{F(y)}"/>'
                 f'<text class="mk-t" x="{F(b.x0-6)}" y="{F(y+4)}" text-anchor="end">{tl}</text>')
    for k in ("noise1-enstro", "noise2-enstro", "noise1-noise2"):
        o.append(b.line(t, np.log10(np.maximum(S[k], 1e-3)), "mk-l m2", 'stroke-width="1"'))
    o.append(b.line(t, np.log10(np.maximum(S["energy-enstro"], 1e-3)), "mk-l m1", 'stroke-width="2"'))
    o.append(f'<text class="mk-t" transform="translate({F(b.x0-44)},{F(b.y0+b.h/2)}) rotate(-90)" text-anchor="middle">SST difference (°C, RMS)</text>')
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY (a: one dot per year; b: ENERGY − ENSTRO)</span>'
           '<span><i class="mk-sw m2"></i>ENSTRO with a tiny temperature nudge, two copies: the yardstick for chance '
           '(a: shaded = their range; b: pairs that differ only by the nudge)</span></div>')
    return svg(680, 260, "Global ACCESS-OM3 at 25 km. (a) Dot chart: yearly percentage change from the ENSTRO run of "
               "whole-depth kinetic energy, surface kinetic energy and sea-level variance, for the ENERGY run and for two "
               "nudged copies of ENSTRO. (b) Root-mean-square difference in daily sea surface temperature between runs "
               "against time, log scale", "".join(o)) + leg


def section():
    J = load()
    y = J["years"]
    how = ("ACCESS-OM3 global 25 km configuration (MOM6 + CICE6, JRA55-do RYF9091, with WOMBAT-lite), the run "
           "<code>MC_25km_jra_ryf+wombatlite-test5.1</code> in <code>/g/data/ik11/outputs/access-om3-025</code>. "
           "Branched on 1 Jan 1920 after 20 model years with ENSTRO. ENSTRO here is the original run itself (years "
           "1920 onwards); a one-month rerun from the same restart matched it bit for bit, so the branches differ from it "
           "only by their one change: ENERGY (one <code>CORIOLIS_SCHEME</code> line, clamp kept on) and two ENSTRO "
           "copies with 10⁻⁶ °C noise added to temperature (seeds 1 and 2). Sweep file <code>om3_25km_ryf.yaml</code> in "
           "<a href=\"https://github.com/chrisb13/mom6-coriolis-configs\">mom6-coriolis-configs</a>. (a) Yearly means "
           "of <code>En</code> in <code>ocean.stats</code>; area mean of ½·<code>speed</code>² from daily surface speed; "
           "area mean of the variance of sea level about each year's mean, from monthly <code>zos</code> and "
           "<code>zossq</code>. (b) Area-weighted RMS difference of daily <code>tos</code>, every fifth day. These "
           "runs save neither daily sea level nor daily surface velocity, hence different measures from the Tasman "
           "figures. Numbers from <code>scripts/om3_25km_compare.py</code>; drawn by <code>scripts/om3_25km.py</code>.")
    badge = f"Model output · ACCESS-OM3 global 25 km, Gadi, {y[0]}–{y[-1]}"
    return (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{figure(J)}'
            f'<p class="mockcap">Left: in each row, read the ENERGY dots (upper line) against the shaded range of the nudged '
            f'copies (lower line). The copies take about {numbers(J)["days_to_half"] / 365:.1f} years to drift half as far apart as ENERGY and ENSTRO, so in the first years they understate chance. Right: how quickly a nudge of a millionth of a degree grows into a different eddy field.</p>'
            f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')


def numbers(J=None):
    J = J or load()
    out = {"years": J["years"], "n_years": len(J["years"])}
    for k, _ in ROWS:
        P = pct(J, k)
        out[k] = dict(energy=(min(P["energy"]), max(P["energy"])),
                      noise=(min(P["noise1"] + P["noise2"]), max(P["noise1"] + P["noise2"])),
                      per_year=[round(x, 2) for x in P["energy"]],
                      n_below=int(sum(e < min(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))),
                      n_above=int(sum(e > max(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))))
    S = J["rms_sst"]; t = np.array(S["day"])
    e = np.array(S["energy-enstro"]); ref = float(np.median(e[t >= t[-1] - 365]))
    nz = np.mean([S[k] for k in ("noise1-enstro", "noise2-enstro", "noise1-noise2")], 0)
    out["sst_ref"] = ref
    out["days_to_half"] = float(t[np.argmax(nz >= 0.5 * ref)]) if (nz >= 0.5 * ref).any() else float("nan")
    out["maps"] = J["maps"]
    return out


def regional():
    """Per-region whole-depth (kez) and surface eddy (eke) kinetic energy, % of ENSTRO, from
    ../data/om3_25km_regional.json (written by om3_25km_regional.py)."""
    R = json.load(open(D.parent / "om3_25km_regional.json"))
    out = {"eddy_rich_frac": R["regions"]["eddy_rich"]["area_frac"]}
    for reg, G in R["regions"].items():
        out[reg] = {}
        for k in ("kez", "ske", "eke"):
            P = G[k]["pct"]
            out[reg][k] = dict(energy=(min(P["energy"]), max(P["energy"])),
                               noise=(min(P["noise1"] + P["noise2"]), max(P["noise1"] + P["noise2"])),
                               n_below=int(sum(e < min(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))),
                               n_above=int(sum(e > max(a, b) for e, a, b in zip(P["energy"], P["noise1"], P["noise2"]))),
                               share=G[k]["share_of_global_diff"])
    return out


def markdown():
    """The §6 global 25 km subsection as it appears in index.md (python om3_25km.py --markdown)."""
    N = numbers()
    r = lambda a: f"{a[0]:+.1f} to {a[1]:+.1f} %"
    y, n = N["years"], N["n_years"]
    def cnt(k):
        return "every year" if N[k]["n_below"] == n else f"{N[k]['n_below']} of {n} years"
    L2 = N["maps"]["last2"]
    nz = lambda d, k: np.mean([d[k][p] for p in ("noise1-enstro", "noise2-enstro", "noise1-noise2")])
    S = N["sshvar"]
    if S["n_below"] == 0 and S["n_above"] == 0:
        ssh = f"Sea-level variance is inside the range of chance ({r(S['energy'])}, copies {r(S['noise'])})."
    else:
        yrs = lambda k: "1 year" if S[k] == 1 else f"{S[k]} years"
        ssh = (f"Sea-level variance shows no consistent difference: {r(S['energy'])} against the copies' {r(S['noise'])}, "
               f"below both copies in {yrs('n_below')}, above both in {yrs('n_above')} and between them in the rest.")
    G = regional()
    import tasman
    T4 = tasman.numbers()["4th"]
    n_of = lambda m: "every year" if m == n else f"{m} of {n} years"
    tz, so, er, ep = G["tasman"]["kez"], G["southern_ocean"]["kez"], G["eddy_rich"]["kez"], G["eddy_poor"]["kez"]
    wbc = all(G[b]["kez"]["energy"][0] < 0 < G[b]["kez"]["energy"][1] for b in ("gulf_stream", "kuroshio", "agulhas"))
    where = (f"Where in the ocean is the difference? Splitting the whole-depth kinetic energy by region (`om3_25km_regional.py`) answers this. "
             f"In a box around the Tasman Sea (145–180°E, 48–25°S) whole-depth kinetic energy with ENERGY differs from ENSTRO's by {r(tz['energy'])}, "
             f"below both copies in {n_of(tz['n_below'])} (copies {r(tz['noise'])}). That is close to the {r(T4['en_energy'])} of the regional Tasman runs at 1/4°, "
             f"so the regional model was not misled by its edges: the Tasman Sea simply responds more than the ocean as a whole. "
             f"Near the surface the Tasman eddies are, if anything, slightly stronger with ENERGY (surface eddy kinetic energy above both copies in {n_of(G['tasman']['eke']['n_above'])}), as in the regional runs, so the loss there is below the surface. "
             f"Most of the global deficit, {100 * so['share']:.0f} %, is in the Southern Ocean (40–65°S, {r(so['energy'])}). "
             f"It is not in the eddy-rich currents: in the {100 * G['eddy_rich_frac']:.0f} % of the ocean with the most surface eddy energy the change is only {r(er['energy'])}, "
             f"and {100 * ep['share']:.0f} % of the deficit is in the remaining {100 - 100 * G['eddy_rich_frac']:.0f} %."
             + (" In the Gulf Stream, Kuroshio and Agulhas boxes it goes up in some years and down in others, with no consistent sign."
               if wbc else "")
             + f" (These regional numbers are computed from monthly output and give a slightly larger global change, {r(G['global']['kez']['energy'])}, than the model's own total above, so read them as where the change is rather than its exact size.)")
    more = "" if n >= 5 else f" The runs are being continued to {y[0] + 4}; the numbers here cover {y[0]}–{y[-1]}."
    return f"""### The whole ocean at 25 km: global ACCESS-OM3 {{ #sec6-25km }}

The Tasman Sea is held in place at its edges by another model. The last test removes that: the global ACCESS-OM3 configuration at 25 km (1/4°), with sea ice, the same physics as the Tasman runs at 1/4°, and the same repeating year of weather. It had already been run for 20 years with ENSTRO. From 1 January 1920 three copies were run alongside it: ENERGY (only `CORIOLIS_SCHEME` changed, clamp kept on) and two nudged copies of ENSTRO. The original run itself serves as ENSTRO; a one-month rerun from the same restart matched it bit for bit, so any difference comes from the one change.{more}

These runs save less than the Tasman runs (no daily sea level or surface currents), so the figure uses what they do save: whole-depth kinetic energy, surface kinetic energy from the daily surface speed, and the variance of sea level, a measure of the eddies.

The result is the same in kind as in the Tasman Sea at 1/4°, but smaller. Whole-ocean kinetic energy with ENERGY differs from ENSTRO's by {r(N['En']['energy'])}, below both nudged copies in {cnt('En')}; the copies stay within {r(N['En']['noise'])}. Surface kinetic energy is lower too ({r(N['ske']['energy'])}, below both copies in {cnt('ske')}; copies {r(N['ske']['noise'])}). {ssh} As at 1/4° in the Tasman Sea, the gap is there from the first year and does not grow.

--8<-- "assets/coriolis-in-mom6/20_sec6_model-output-om3-25km-global.html"

The nudged copies take about {N['days_to_half'] / 365:.1f} years to drift half as far apart as ENERGY and ENSTRO (right panel), so in the first years they understate chance. The kinetic-energy gap is just as clear in the later years, when they have drifted apart. The mean sea level shows the same thing: averaged over {L2['years'][0]}–{L2['years'][-1]}, ENERGY's differs from ENSTRO's by {L2['ssh_cm']['energy-enstro']:.1f} cm (root mean square over the ocean), about twice the {nz(L2, 'ssh_cm'):.1f} cm that separates the copies.

{where}

So in the global model at 25 km the choice of scheme changes the ocean's kinetic energy by about one per cent: a real but small effect. The Tasman Sea is one of the places where it is largest, in the global run as in the regional ones.

!!! note "Cautions"

    The runs are short ({n} years): the deep ocean has hardly begun to respond, and a slow drift could still appear. Two nudged copies give only a rough yardstick. ENERGY was compared only with ENSTRO here; the other schemes were run only in the Tasman Sea. And none of this says which scheme is closer to the real ocean.
"""


if __name__ == "__main__":
    import pprint, sys
    if "--markdown" in sys.argv:
        print(markdown())
    else:
        pprint.pprint(numbers(), width=140)
