"""§6 subsection: the global ACCESS-OM3 25 km run, ENERGY against ENSTRO with two noise members.
Data: ../data/om3_25km.json, written by om3_25km_compare.py. Same figure conventions as tasman.py:
ENERGY m1, ENSTRO and its nudged copies m2."""
import json, math
from pathlib import Path
import numpy as np
from mockups import Ax, svg, F

D = Path(__file__).resolve().parent.parent / "data/om3_25km.json"
ROWS = [("KE", "kinetic energy, whole depth"), ("ske", "kinetic energy, surface"), ("sshvar", "sea-level variance (eddies)")]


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
           "of kinetic energy summed over all layers (<code>KE</code> in <code>ocean.stats.nc</code>); area mean of ½·<code>speed</code>² from daily surface speed; "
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
    zb = np.array(J["KE_band"]["enstro"]); out["bands"] = []
    for b, name in enumerate(J["KE_band"]["bands"]):
        Q = {m: 100 * (np.array(J["KE_band"][m])[:, b] / zb[:, b] - 1) for m in ("energy", "noise1", "noise2")}
        nzs = np.concatenate([Q["noise1"], Q["noise2"]])
        out["bands"].append(dict(name=name, energy=(float(Q["energy"].min()), float(Q["energy"].max())),
                                 noise=(float(nzs.min()), float(nzs.max())),
                                 n_below=int(sum(e < min(a, c) for e, a, c in zip(Q["energy"], Q["noise1"], Q["noise2"])))))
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


def meke_text(r):
    """One sentence on the eddy parameterisation, from data/om3_25km_meke.json (written by om3_25km_meke.py)."""
    import numpy as np
    M = json.load(open(Path(__file__).resolve().parent.parent / "data/om3_25km_meke.json"))
    def pc(reg):
        e = np.array(M[reg]["enstro"]); f = lambda m: 100 * (np.array(M[reg][m]) / e - 1)
        en, n1, n2 = f("energy"), f("noise1"), f("noise2")
        below = int(((en < n1) & (en < n2)).sum()); above = int(((en > n1) & (en > n2)).sum())
        return (float(en.min()), float(en.max())), (float(min(n1.min(), n2.min())), float(max(n1.max(), n2.max()))), below, above, len(e)
    g, gn, gb, _, ny = pc("global"); t, tn, _, ta, _ = pc("tasman")
    every = lambda k: "every year" if k == ny else f"{k} of {ny} years"
    return (f" The eddy parameterisation does not explain the loss. The viscosity that MEKE adds (`MEKE_KU`; the GM diffusivity is at most half of it) "
            f"changes with ENERGY by {r(g)} over the whole ocean, below both copies in {every(gb)} (copies {r(gn)}); a weaker parameterisation would leave more kinetic energy, not less. It changes by {r(t)} in the Tasman box, "
            f"above both copies in {every(ta)} (copies {r(tn)}). But in the Tasman box it is tiny, below {math.ceil(100 * max(M['tasman_p90'])) / 100:.2f} m² s⁻¹ over 90 % of the area, "
            f"so GM is close to off there (`om3_25km_meke.py`).")


def gm_caution():
    """Caution sentence: GM is on in the Southern Ocean, where most of the loss is; ANU-TUB has no GM at all."""
    import numpy as np
    here = Path(__file__).resolve().parent.parent / "data"
    M = json.load(open(here / "om3_25km_meke.json")); R = json.load(open(here / "om3_25km_regional.json"))
    e = np.array(M["southern_ocean"]["enstro"]); f = lambda m: 100 * (np.array(M["southern_ocean"][m]) / e - 1)
    en, n1, n2 = f("energy"), f("noise1"), f("noise2")
    assert ((en < n1) & (en < n2)).all()
    share = 100 * R["regions"]["southern_ocean"]["kez"]["share_of_global_diff"]
    ku = 10 * round(float(e.mean()) / 10)
    return (f"The global run has OM3's eddy parameterisation, which ANU-TUB and the finer Tasman runs do not ([Appendix E](#appE)). "
            f"It is weak in the Tasman Sea but strong in the Southern Ocean (40–65°S), where {share:.0f} % of the whole-ocean loss is: "
            f"there MEKE's viscosity averages about {ku} m² s⁻¹, so the GM diffusivity is at most about {ku // 2} m² s⁻¹ "
            f"(inferred from `MEKE_KU`; the GM diffusivity itself is not saved). "
            f"With ENERGY MEKE's viscosity falls by {-en.max():.1f} to {-en.min():.1f} %, below both copies in every year. "
            f"That looks like a response to the changed flow rather than the cause of the loss (here MEKE draws its energy only from GM's own work, and a weaker GM would leave more kinetic energy, not less), "
            f"but these runs cannot separate the scheme from the parameterisation; a run with GM held fixed could.")



# ------------------------------------------------------------------ maps (figures 22 and 23)
# Pure SVG: each map is a few <path>s, one per colour class, made of the runs of equal-class cells along each row.
# Theme-aware through the page's CSS variables: --ph (less, purple) and --gold (more), with fill-opacity steps; purple and
# gold keep clear of the blue (ENERGY) and orange (ENSTRO family) of the dot charts.
NEG, POS, LAND = "var(--ph)", "var(--gold)", "fill:var(--mut);fill-opacity:.35"
OPAC = (".25", ".5", ".75", "1")
PX = 2.4                                                   # pixels per 2-degree cell
W, X0 = 480, 40                                            # narrow figures, so that text stays readable on a phone
NARROW = 'class="mk" style="max-width:600px;margin:0 auto"'   # ... and not oversized on a wide screen
LONLAB = {0: "0°", 60: "60°E", 120: "120°E", 180: "180°", 240: "120°W", 300: "60°W", 360: "0°"}


def _map(grid, lat0, deg, x0, y0, cls, lat_max):
    """grid rows south to north from lat0; cls(value) -> None (land), 0 (no fill) or ±1..±4. Returns svg, height."""
    rows = [r for k, r in enumerate(grid) if lat0 + deg * (k + 1) <= lat_max]
    n = len(rows); runs = {}
    for k, r in enumerate(rows):
        y = n - 1 - k                                       # in cells; the group below scales cells to pixels
        i = 0
        while i < len(r):
            c = cls(r[i]); j = i
            while j + 1 < len(r) and cls(r[j + 1]) == c:
                j += 1
            if c != 0:
                runs.setdefault(c, []).append(f"M{i} {y}h{j - i + 1}v1h-{j - i + 1}z")
            i = j + 1
    o = [f'<g transform="translate({F(x0)},{F(y0)}) scale({PX})">']
    for c, d in sorted(runs.items(), key=lambda kv: (kv[0] is not None, kv[0] or 0)):
        st = LAND if c is None else f"fill:{NEG if c < 0 else POS};fill-opacity:{OPAC[abs(c) - 1]}"
        o.append(f'<path style="{st}" d="{"".join(d)}"/>')
    o.append("</g>")
    w, h = len(rows[0]) * PX, n * PX
    o.append(f'<rect class="mk-frame" x="{F(x0)}" y="{F(y0)}" width="{F(w)}" height="{F(h)}"/>')
    top = lat0 + deg * n
    for la in range(-60, 61, 30):
        if lat0 < la < top:
            y = y0 + (top - la) / deg * PX
            o.append(f'<line class="mk-tick" x1="{x0 - 4}" y1="{F(y)}" x2="{x0}" y2="{F(y)}"/>'
                     f'<text class="mk-t" x="{x0 - 6}" y="{F(y + 4)}" text-anchor="end">'
                     f'{"0°" if la == 0 else f"{abs(la)}°{chr(83) if la < 0 else chr(78)}"}</text>')
    return "".join(o), h, (lambda lon, lat: (x0 + lon / deg * PX, y0 + (top - lat) / deg * PX))


def _lonticks(x0, y, deg):
    return "".join(f'<line class="mk-tick" x1="{F(x0 + l / deg * PX)}" y1="{F(y)}" x2="{F(x0 + l / deg * PX)}" y2="{F(y + 4)}"/>'
                   f'<text class="mk-t" x="{F(x0 + l / deg * PX)}" y="{F(y + 16)}" text-anchor="middle">{t}</text>'
                   for l, t in LONLAB.items())


def _box(xy, b, label, anchor="start", dx=0, dy=-4):
    (xa, ya), (xb, yb) = xy(b[0], b[3]), xy(b[1], b[2])
    lx = (xa if anchor == "start" else xb if anchor == "end" else (xa + xb) / 2) + dx
    return (f'<rect x="{F(xa)}" y="{F(ya)}" width="{F(xb - xa)}" height="{F(yb - ya)}" style="fill:none;stroke:var(--fg);stroke-width:1.2"/>'
            f'<text class="mk-t mk-lbl" x="{F(lx)}" y="{F(ya + dy if dy < 0 else yb + dy)}" text-anchor="{anchor}">{label}</text>')


def _key(x0, y, edges, title, mid):
    """Colour key: four purple steps, a blank middle, four gold steps; edges = 8 boundary labels."""
    w = 34; o = [f'<text class="mk-t" x="{F(x0)}" y="{F(y - 6)}">{title}</text>']
    cl = [-4, -3, -2, -1, 0, 1, 2, 3, 4]
    for k, c in enumerate(cl):
        st = ("fill:none;stroke:var(--mut);stroke-width:.8" if c == 0 else
              f"fill:{NEG if c < 0 else POS};fill-opacity:{OPAC[abs(c) - 1]}")
        o.append(f'<rect x="{F(x0 + k * w)}" y="{F(y)}" width="{w}" height="10" style="{st}"/>')
    for k, e in enumerate(edges):
        o.append(f'<text class="mk-t" x="{F(x0 + (k + 1) * w)}" y="{F(y + 24)}" text-anchor="middle">{e}</text>')
    xl = x0 + 9 * w + 18
    o.append(f'<rect x="{F(xl)}" y="{F(y)}" width="{w}" height="10" style="{LAND}"/>'
             f'<text class="mk-t" x="{F(xl + w + 6)}" y="{F(y + 9)}">land</text>')
    o.append(f'<text class="mk-t" x="{F(x0)}" y="{F(y + 40)}">{mid}</text>')
    return "".join(o)


def _ke_cls(v):
    if v is None:
        return None
    a = abs(v)
    k = 0 if a < 2 else 1 if a < 5 else 2 if a < 10 else 3 if a < 20 else 4
    return k if v > 0 else -k


def load_regional_map():
    return json.load(open(D.parent / "om3_25km_regional_map.json"))


REGLAB = [("tasman", "Tasman", "end", 0, -4), ("gulf_stream", "Gulf Stream", "middle", 0, -4),
          ("kuroshio", "Kuroshio", "middle", 0, -4), ("agulhas", "Agulhas", "start", 0, 14)]


def boxes_text(keys):
    G = json.load(open(D.parent / "om3_25km_regional.json"))["boxes"]
    lo = lambda v: f"{v}°E" if v <= 180 else f"{360 - v}°W"
    la = lambda v: f"{abs(v)}°{'S' if v < 0 else 'N'}"
    ln = lambda b: "all longitudes" if b[1] - b[0] >= 360 else f"{lo(b[0])}–{lo(b[1])}"
    return "; ".join(f"{lab} {ln(G[k])}, {la(G[k][2])}–{la(G[k][3])}" for k, lab in keys)


def regional_figure(R):
    """Two maps on one scale: (a) ENERGY against ENSTRO, (b) a nudged copy against ENSTRO (chance)."""
    G = json.load(open(D.parent / "om3_25km_regional.json"))["boxes"]
    deg, lat0, x0 = R["deg"], R["lat0"], X0
    o = []; y = 24
    for p, (m, title) in enumerate([("energy", "(a) ENERGY against ENSTRO"), ("noise1", "(b) a nudged copy against ENSTRO: chance")]):
        svgm, h, xy = _map(R[m], lat0, deg, x0, y, _ke_cls, 80)
        o.append(f'<text class="mk-h" x="{x0}" y="{y - 8}">{title}</text>' + svgm)
        if p == 0:
            for k, lab, anc, dx, dy in REGLAB:
                o.append(_box(xy, G[k], lab, anc, dx, dy))
            so = G["southern_ocean"]
            for la in (so[2], so[3]):
                ya = xy(0, la)[1]
                o.append(f'<line x1="{F(x0)}" y1="{F(ya)}" x2="{F(x0 + 180 * PX)}" y2="{F(ya)}" style="stroke:var(--fg);stroke-width:1;stroke-dasharray:5 4"/>')
            o.append(f'<text class="mk-t mk-lbl" x="{F(x0 + 180 * PX - 4)}" y="{F(xy(0, so[3])[1] - 4)}" text-anchor="end">Southern Ocean</text>')
        y += h + (30 if p == 0 else 0)
    o.append(_lonticks(x0, y, deg))
    o.append(_key(x0, y + 50, ["-20", "-10", "-5", "-2", "+2", "+5", "+10", "+20"],
                  f"whole-depth kinetic energy, % change from ENSTRO, {R['years'][0]}–{R['years'][-1]}",
                  "purple: less than ENSTRO · gold: more"))
    H = y + 50 + 48
    return svg(W, H, f"Two world maps of the change in whole-depth kinetic energy from the ENSTRO run, in per cent, "
               f"{R['years'][0]}–{R['years'][-1]} means on 2-degree cells: (a) the ENERGY run, with the Tasman, Gulf Stream, "
               f"Kuroshio and Agulhas boxes and the Southern Ocean band (40–65°S) marked; (b) a nudged copy of ENSTRO, "
               f"showing what chance alone does", "".join(o)).replace('class="mk"', NARROW, 1)


def regional_section():
    R = load_regional_map()
    f, lt, gt, y = R["frac_abs_gt5"], R["frac_lt_m5"], R["frac_gt_p5"], R["years"]
    P = lambda d, k="energy": f"{100 * d[k]:.0f}\u00a0%"
    Pc = lambda d: (lambda a, b: f"{a:.0f}\u00a0%" if a == b else f"{a:.0f}–{b:.0f}\u00a0%")(*sorted(round(100 * d[k]) for k in ("noise1", "noise2")))
    how = ("The same runs as the figure above. Whole-depth kinetic energy (monthly <code>KE</code> × <code>thkcello</code> "
           "summed over depth) averaged over "
           f"{y[0]}–{y[-1]}, summed over 2° × 2° cells by the model cells' centres, and expressed as the per cent change "
           "from ENSTRO in each cell. Only the years after the nudged copies have drifted apart are used (they take about "
           f"{numbers()['days_to_half'] / 365:.1f} years). Cells with any ocean are drawn; grey is land. Boxes: "
           + boxes_text([("tasman", "Tasman"), ("gulf_stream", "Gulf Stream"), ("kuroshio", "Kuroshio"), ("agulhas", "Agulhas"),
                         ("southern_ocean", "Southern Ocean")]) + ". "
           "Maps from <code>scripts/om3_25km_regional.py</code> (<code>stats</code> step, "
           "<code>data/om3_25km_regional_map.json</code>); drawn by <code>scripts/om3_25km.py</code>.")
    badge = f"Model output · ACCESS-OM3 global 25 km, Gadi, {y[0]}–{y[-1]}"
    return (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{regional_figure(R)}'
            f'<p class="mockcap">The bottom map is what chance alone does. ENERGY changes the kinetic energy by more than '
            f'5\u00a0% over {P(f)} of the ocean\'s area, a nudged copy over {Pc(f)}. The changes go both ways, but purple (less '
            f'with ENERGY) covers more than gold: {P(lt["global"])} against {P(gt["global"])} of the ocean, and '
            f'{P(lt["southern_ocean"])} against {P(gt["southern_ocean"])} in the Southern Ocean between the dashed lines '
            f'(copies: {Pc(lt["global"])} against {Pc(gt["global"])}).</p>'
            f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')


# ------------------------------------------------------------------ sea level against satellites (figure 23)
SSH_ROWS = [("global", "whole ocean"), ("southern_ocean", "Southern Ocean"), ("tasman", "Tasman box"),
            ("eac_extension", "EAC extension"), ("gulf_stream", "Gulf Stream"), ("kuroshio", "Kuroshio"),
            ("agulhas", "Agulhas")]
FAM = ("enstro", "noise1", "noise2")                      # ENSTRO and its two nudged copies: the yardstick


def load_ssh():
    return json.load(open(D.parent / "om3_25km_ssh_obs.json")), json.load(open(D.parent / "om3_25km_ssh_obs_map.json"))


def ssh_numbers(S=None):
    """Per region, the model's error against the satellites for each run, and how it changes from ENSTRO's (%):
    misfit = RMS over 1-degree cells of model minus observed std; gap = observed minus model std, area means.
    ENERGY's change is judged against the two nudged copies' changes: 'within' if no larger than theirs, 'beyond' if
    more than twice the largest, 'marginal' in between."""
    S = S or load_ssh()[0]
    out = {}
    for r, R in S["regions"].items():
        o = R["obs_mean_std_cm"]
        ms = ("energy",) + FAM
        ratio = {m: R[m]["mean_std_cm"] / o for m in ms}
        rm = {m: R[m]["rmse_cm"] for m in ms}
        gap = {m: o - R[m]["mean_std_cm"] for m in ms}
        pct = {m: 100 * (rm[m] / rm["enstro"] - 1) for m in ms}
        gpct = {m: 100 * (gap[m] / gap["enstro"] - 1) for m in ms}
        cop = max(abs(pct[m]) for m in FAM[1:])
        e = abs(pct["energy"])
        out[r] = dict(obs=o, ratio=ratio, rmse=rm, pct=pct, gap=gap, gap_pct=gpct,
                      copies=(min(pct[m] for m in FAM[1:]), max(pct[m] for m in FAM[1:])),
                      gap_copies=(min(gpct[m] for m in FAM[1:]), max(gpct[m] for m in FAM[1:])),
                      verdict="within" if e <= cop else "beyond" if e > 2 * cop else "marginal")
    return out


def _ratio_cls(a, b):
    if a is None or b is None or b <= 0:
        return None
    r = a / b
    if 1 / 1.1 <= r <= 1.1:
        return 0
    q = r if r > 1 else 1 / r
    k = 1 if q <= 1.25 else 2 if q <= 1.5 else 3 if q <= 2 else 4
    return k if r > 1 else -k


def ssh_figure(S, Mp):
    """(a) map of ENSTRO / observed sea-level std; (b) the same ratio by region for every run; (c) misfit, change from ENSTRO."""
    deg, lat0, x0 = Mp["deg"], Mp["lat0"], X0
    grid = [[(e, ob) for e, ob in zip(re, ro)] for re, ro in zip(Mp["enstro_std_cm"], Mp["obs_std_cm"])]
    cls = lambda v: _ratio_cls(*v)
    o = [f'<text class="mk-h" x="{x0}" y="16">(a) the error being tested: model ÷ observed variability</text>']
    svgm, h, xy = _map(grid, lat0, deg, x0, 24, cls, 60)
    o.append(svgm)
    G = json.load(open(D.parent / "om3_25km_regional.json"))["boxes"]
    for k, lab, anc, dx, dy in REGLAB:
        o.append(_box(xy, G[k], lab, anc, dx, dy))
    e = G["eac_extension"]; (xa, ya), (xb, yb) = xy(e[0], e[3]), xy(e[1], e[2])
    o.append(f'<rect x="{F(xa)}" y="{F(ya)}" width="{F(xb - xa)}" height="{F(yb - ya)}" '
             f'style="fill:none;stroke:var(--fg);stroke-width:1;stroke-dasharray:3 2"/>'
             f'<text class="mk-t mk-lbl" x="{F(xa - 3)}" y="{F((ya + yb) / 2 + 4)}" text-anchor="end">EAC</text>')
    y = 24 + h
    o.append(_lonticks(x0, y, deg))
    o.append(_key(x0, y + 46, ["0.5", "0.67", "0.8", "0.9", "1.1", "1.25", "1.5", "2"],
                  "model (ENSTRO) ÷ observed", "purple: the model varies less than observed · gold: more"))
    N = ssh_numbers(S)
    yc = y + 46 + 46 + 38
    nr, RH = len(SSH_ROWS), 24
    lim = 2 * math.ceil(max(abs(N[r][k][m]) for r, _ in SSH_ROWS for k in ("pct", "gap_pct") for m in N[r][k]) / 2 + 0.25)
    axes = []
    for p, (k, title, xl) in enumerate([("pct", "(b) misfit to satellites", "change from ENSTRO (%)"),
                                         ("gap_pct", "(c) shortfall in variability", "change from ENSTRO (%)")]):
        ax = Ax(108 + p * 190, yc, 160, RH * nr, (-lim, lim), (0, nr))
        o.append(ax.frame(xt=[-lim, -lim // 2, 0, lim // 2, lim], xlab=xl, title=title, fmt="{:+g}"))
        o.append(f'<line class="mk-ref" x1="{F(ax.X(0))}" y1="{F(ax.y0)}" x2="{F(ax.X(0))}" y2="{F(ax.y0 + ax.h)}"/>'
                 f'<text class="mk-t mk-lbl" x="{F(ax.X(-lim) + 3)}" y="{F(ax.y0 + ax.h - 5)}">smaller</text>'
                 f'<text class="mk-t mk-lbl" x="{F(ax.X(lim) - 3)}" y="{F(ax.y0 + ax.h - 5)}" text-anchor="end">larger</text>')
        axes.append((ax, k))
    for i, (r, lab) in enumerate(SSH_ROWS):
        yy = axes[0][0].Y(nr - 0.5 - i)
        o.append(f'<text class="mk-t" x="{F(axes[0][0].x0 - 6)}" y="{F(yy + 4)}" text-anchor="end">{lab}</text>')
        for ax, k in axes:
            val = N[r][k]; cp = [val[m] for m in FAM[1:]]
            o.append(f'<rect class="m2" opacity="0.25" x="{F(ax.X(min(cp)))}" y="{F(yy + 1)}" '
                     f'width="{F(max(ax.X(max(cp)) - ax.X(min(cp)), 2))}" height="10"/>')
            for v in cp:
                o.append(f'<circle class="m2" cx="{F(ax.X(v))}" cy="{F(yy + 6)}" r="3"/>')
            o.append(f'<circle class="m1" cx="{F(ax.X(val["energy"]))}" cy="{F(yy - 6)}" r="3"/>')
    H = yc + RH * nr + 40
    leg = ('<div class="mk-leg"><span><i class="mk-sw m1"></i>ENERGY</span>'
           '<span><i class="mk-sw m2"></i>ENSTRO with a tiny temperature nudge, two copies: the yardstick for chance (shaded = their range)</span></div>')
    return svg(W, H, "Sea-level variability in the global 25 km model against satellite altimetry. (a) World map of the "
               "model's (ENSTRO) standard deviation of sea level divided by the observed one, 60°S–60°N. (b) and (c) Dot "
               "charts for seven regions: per cent change from ENSTRO's in the misfit to the observations and in the "
               "shortfall of the model's variability below the observed, for ENERGY and two nudged copies of ENSTRO", "".join(o)).replace('class="mk"', NARROW, 1) + leg


def ssh_section():
    S, Mp = load_ssh()
    N = ssh_numbers(S)
    yo, ym = S["obs_years"], S["model_years"]
    how = ("Model: standard deviation of sea level at each point over the five years "
           f"{ym[0]}–{ym[-1]}, from the monthly means of <code>zos</code> and of <code>zos</code>² (<code>zossq</code>, "
           "averaged online every time step, so it holds all the fast variability), about the five-year mean; it includes "
           "the seasonal cycle. Observations: daily absolute dynamic topography, CMEMS "
           "<code>SEALEVEL_GLO_PHY_L4_MY_008_047</code> (0.125°), standard deviation over "
           f"{yo[0]}–{yo[-1]}, the last five complete years. The model's weather repeats one year (RYF), so its years "
           "are not these years; only the length of the record matches. Both averaged onto 1° cells; compared over "
           "60°S–60°N where both have data. (a) ENSTRO's standard deviation ÷ the observed. (b) Misfit = root mean square, over "
           "the region's 1° cells, of model minus observed standard deviation. (c) Shortfall = observed minus model "
           "standard deviation, area means. Both as per cent change from ENSTRO's value; 0 = ENSTRO. "
           "Regions: " + boxes_text([(r, l if r != "eac_extension" else "EAC extension (dashed)") for r, l in SSH_ROWS[1:]])
           + ". The map uses 2° cells. Numbers from <code>scripts/om3_25km_ssh_obs.py</code> "
           "(<code>data/om3_25km_ssh_obs.json</code>, <code>data/om3_25km_ssh_obs_map.json</code>); drawn by "
           "<code>scripts/om3_25km.py</code>. Method after the ACCESS-OM3 evaluation notebook "
           "<code>notebooks/SSH.ipynb</code> in ACCESS-Community-Hub/access-om3-paper-1.")
    badge = f"Model output and observations · ACCESS-OM3 25 km, {ym[0]}–{ym[-1]}; satellites, {yo[0]}–{yo[-1]}"
    g = N["global"]["ratio"]["enstro"]
    best = [lab for r, lab in SSH_ROWS if N[r]["verdict"] == "beyond" and N[r]["pct"]["energy"] < 0]
    names = " and the ".join(best).replace("Tasman box", "Tasman box").replace("EAC extension", "EAC extension")
    return (f'<div class="fig figsvg"><div class="mockbadge realbadge">{badge}</div>{ssh_figure(S, Mp)}'
            f'<p class="mockcap">The map shows the error being tested: the model\'s sea level varies less than the real '
            f'ocean\'s, about {100 * g:.0f}\u00a0% as much over the whole ocean and least where strong currents leave the coast, '
            f'as expected at 1/4°. In (b) and (c), read each ENERGY dot against the shaded range of the nudged copies: '
            f'ENERGY makes the error clearly smaller in the {names}, and changes it no more than chance, or only just '
            f'more, elsewhere.</p>'
            f'<details class="cdet"><summary>How this was made</summary><p>{how}</p></details></div>')


def ssh_text():
    """The paragraph on sea level against satellites (figure 23), numbers from data/om3_25km_ssh_obs.json."""
    S = load_ssh()[0]; N = ssh_numbers(S)
    yo = S["obs_years"]
    v = {r: N[r]["verdict"] for r, _ in SSH_ROWS}
    better = [r for r in v if v[r] == "beyond" and N[r]["pct"]["energy"] < 0]
    worse = [r for r in v if v[r] in ("beyond", "marginal") and N[r]["pct"]["energy"] > 0]
    same = [r for r in v if v[r] == "within"]
    assert better == ["tasman", "eac_extension"] and worse == ["kuroshio", "agulhas"] and not set(v) - set(better + worse + same), \
        "the wording below assumes this split"
    c = lambda a: f"{a[0]:+.1f} to {a[1]:+.1f} %".replace("-0.0", "+0.0")
    one = lambda r: f"{N[r]['pct']['energy']:+.1f} % (copies {c(N[r]['copies'])})"
    se = [N[r]["pct"]["energy"] for r in same]; sc = [x for r in same for x in N[r]["copies"]]
    return (f"**Against observations.** Does either scheme bring the model closer to the real ocean? Satellites measure how much "
            f"sea level rises and falls at each place, which in the strong currents mostly reflects eddies (`om3_25km_ssh_obs.py`). "
            f"At 1/4° the model varies too little where boundary currents leave the coast, as expected (map below), so the test is "
            f"whether ENERGY shrinks that error by more than a nudge does. The model's five repeating years are compared with "
            f"{yo[0]}–{yo[-1]}; they match in length only. In the Tasman box ENERGY changes the misfit to the observations from "
            f"ENSTRO's by "
            f"{one('tasman')}, and in the East Australian Current extension by {one('eac_extension')}: it closes "
            f"{-N['tasman']['gap_pct']['energy']:.0f} and {-N['eac_extension']['gap_pct']['energy']:.0f} % of the shortfall in variability, "
            f"in line with its slightly stronger surface eddies there. In the Agulhas, {one('agulhas')}, it is slightly worse, only "
            f"just beyond chance, and in the Kuroshio, {one('kuroshio')}, barely so"
            + ("" if N["kuroshio"]["gap_pct"]["energy"] > N["kuroshio"]["gap_copies"][1] else " (and within chance for the shortfall)")
            + f". Over the whole ocean, the Southern Ocean and the Gulf "
            f"Stream its changes ({min(se):+.1f} to {max(se):+.1f} %) are no larger than the copies' own ({min(sc):+.1f} to "
            f"{max(sc):+.1f} %). So ENERGY is slightly better than ENSTRO in the Tasman Sea, possibly slightly worse in the Agulhas, "
            f"and no different over the whole ocean.")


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
             + meke_text(r)
             )
    B = N["bands"]
    every = [b for b in B if b["n_below"] == n]
    depth = ("By depth the loss grows downwards: " + ", ".join(f"{r(b['energy'])} in {b['name'].replace('below 3 km', 'the water below 3 km')}" for b in B)
             + ((", below both copies in every year" if len(every) == len(B) else
                 f", below both copies in every year (near the surface in {B[0]['n_below']} of {n})")
                if len(every) == len(B) or (len(every) == len(B) - 1 and B[0] not in every) else "") + ".")
    lo, hi = sorted(abs(x) for x in N["KE"]["energy"])
    size = f"about {lo:.1f}–{hi:.1f} per cent".replace(".0–", "–").replace(".0 per", " per")
    more = "" if n >= 5 else f" The runs are being continued to {y[0] + 4}; the numbers here cover {y[0]}–{y[-1]}."
    return f"""### The whole ocean at 1/4° (25 km): global ACCESS-OM3 {{ #sec6-25km }}

The Tasman Sea is held in place at its edges by another model. The last test removes that: the global ACCESS-OM3 configuration at 25 km (1/4°), with sea ice, the same time steps, viscosity, mixing and eddy parameterisation as the Tasman runs at 1/4° (the equation of state, the vertical levels and a few bug-fix switches differ; [Appendix E](#appE)), and the same repeating year of weather. The test uses four runs, all starting from the original run's restart at 1 January 1920 (`restart019`):

- **ENSTRO**: the original run itself, `MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028`, already run for 20 years with ENSTRO (listed on the [ACCESS-OM3 experiments page](https://access-om3-configs.access-hive.org.au/latest/Experiments/); output in `/g/data/ik11/outputs/access-om3-025/`). A one-month rerun from the same restart matched it bit for bit, so any difference comes from the one change.
- **ENERGY**: `om3_25km_ryf-energy`, with only `CORIOLIS_SCHEME` changed (clamp kept on).
- **Two nudged copies of ENSTRO**: `om3_25km_ryf-noise1` and `om3_25km_ryf-noise2`, the yardstick for chance.{more}

These runs save less than the Tasman runs (no daily sea level or surface currents), so the figure uses what they do save: whole-depth kinetic energy, surface kinetic energy from the daily surface speed, and the variance of sea level about each year's mean (mostly eddies, though it also holds the seasonal cycle).

The result is the same in kind as in the Tasman Sea at 1/4°, but smaller. Whole-ocean kinetic energy with ENERGY differs from ENSTRO's by {r(N['KE']['energy'])}, below both nudged copies in {cnt('KE')}; the copies stay within {r(N['KE']['noise'])}. {depth} Surface kinetic energy is lower too ({r(N['ske']['energy'])}, below both copies in {cnt('ske')}; copies {r(N['ske']['noise'])}). {ssh} As at 1/4° in the Tasman Sea, the gap is there from the first year and does not grow.

--8<-- "assets/coriolis-in-mom6/20_sec6_model-output-om3-25km-global.html"

The nudged copies take about {N['days_to_half'] / 365:.1f} years to drift half as far apart as ENERGY and ENSTRO (right panel), so in the first years they understate chance. The kinetic-energy gap is just as clear in the later years, when they have drifted apart. The mean sea level shows the same thing: averaged over {L2['years'][0]}–{L2['years'][-1]}, ENERGY's differs from ENSTRO's by {L2['ssh_cm']['energy-enstro']:.1f} cm (root mean square over the ocean), about twice the {nz(L2, 'ssh_cm'):.1f} cm that separates the copies.

{where}

--8<-- "assets/coriolis-in-mom6/22_sec6_model-output-om3-25km-regional.html"

So in the global model at 25 km the choice of scheme changes the ocean's kinetic energy by {size}: a real but small effect that grows with depth. The Tasman Sea is one of the places where it is strongest, in the global run as in the regional ones.

{ssh_text()}

--8<-- "assets/coriolis-in-mom6/23_sec6_model-output-om3-25km-ssh-obs.html"

!!! note "Cautions"

    The runs are short ({n} years): the deep ocean has hardly begun to respond, and a slow drift could still appear. Two nudged copies give only a rough yardstick. ENERGY was compared only with ENSTRO here; the other schemes were run only in the Tasman Sea. {gm_caution()} The test against satellites finds ENERGY slightly closer to the observed sea-level variability in the Tasman Sea and possibly slightly further in the Agulhas; it rests on two nudged copies, five repeating model years against five real ones (alike in length only), one surface quantity and one grid spacing.
"""


if __name__ == "__main__":
    import pprint, sys
    if "--markdown" in sys.argv:
        print(markdown())
    else:
        pprint.pprint(numbers(), width=140)
