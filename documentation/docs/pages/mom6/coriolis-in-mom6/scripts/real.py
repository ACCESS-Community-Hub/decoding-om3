"""Figures drawn from the toy, gyre and jet runs (mom6-coriolis-configs sweeps; found through paths.py).

Same drawing helpers and theme tokens as mockups.py. mockups.box() asks fig(key) first and
falls back to the mock-up when this returns None (run output missing).
"""
import os, pathlib
import numpy as np
import netCDF4
from mockups import Ax, svg, legend, SCH, SHORT, F
import paths

R = pathlib.Path(os.environ.get("EXP_DIR") or pathlib.Path(__file__).resolve().parent.parent / "runs/exp")
TAG = ["energy", "enstro", "ah90", "al81", "alblend", "robust"]
F0, BETA, KH = 1e-4, 2e-11, 8400.0
DM = (KH / BETA) ** (1 / 3)  # Munk width, m


R2 = R.parent / "exp2"  # jets rerun: 400 days, larger initial kick


LAB = paths.ARCHIVE  # Experiment Generator + payu archives (13 Nov); identical to runs/exp2 except
                                       # jetB-robust (1 ulp, processor layout), so figures read these first


def where(rel):
    """Output dir for a case such as 'jet{A,B,C,S}/x' or 'gyre/x': jetC from paths.JET_C; else EG archive if present, else runs/exp2, else runs/exp."""
    if not os.environ.get("EXP_DIR"):
        exp, case = rel.split("/")
        if exp == "jetC": return paths.JET_C / case  # made by hand (../reproduce.md), not by the Experiment Generator
        for repo in (("coriolis_gyre3", "coriolis_gyre2", "coriolis_gyre") if exp == "gyre" else ("coriolis_jet",)):  # gyre2: KH 67200 (Munk tests)
            hits = sorted(LAB.glob(f"{repo}-{exp}-{case}-[0-9a-f]*/output000"))
            if hits: return hits[0]
        if (R2 / rel).exists(): return R2 / rel
    return R / rel


def ok(*rel):
    return all((where(r) / "snap.nc").exists() and (where(r) / "ocean.stats.nc").exists() for r in rel)


def nc(rel, f="snap.nc"):
    return netCDF4.Dataset(where(rel) / f)


# ---------------------------------------------------------------- rung 1 gyre
def psi(rel):
    d = nc(rel); v = d["v"][-1, 0].filled(0.0); x = d["xh"][:] * 1e3; y = d["yq"][:] * 1e3
    dx = x[1] - x[0]
    return x, y, np.cumsum(v * 1000.0 * dx, axis=1) / 1e6  # Sv, from the west wall


def gyre():
    runs = ["gyre/norot", "gyre/fplane"] + [f"gyre/{t}" for t in TAG]
    if not ok(*runs): return None
    import re as _re
    KH = float(_re.search(r"^KH\s*=\s*([^!\s]+)", (where("gyre/enstro") / "MOM_parameter_doc.all").read_text(), _re.M)[1].replace("E", "e"))
    DM = (KH / BETA) ** (1 / 3)
    o = []
    for k, (r, t) in enumerate([(runs[0], "no rotation"), (runs[1], "uniform rotation"), ("gyre/enstro", "f grows northward")]):
        x, y, p = psi(r); m = np.abs(p).max()
        a = Ax(20 + k * 150, 40, 130, 130, (0, 2e6), (0, 2e6))
        o.append(a.frame(title=t) + a.contours(x, y, p / m * np.sign(p.sum()), np.linspace(0.1, 0.9, 5)))
        o.append(f'<text class="mk-t" x="{F(a.x0+65)}" y="{F(a.y0+148)}" text-anchor="middle">{m:.1f} Sv max</text>')
    a = Ax(520, 40, 140, 190, (0, 6), (-0.3, 1.05))
    o.append(a.frame(xt=(0, 2, 4, 6), yt=(0, 0.5, 1), xlab="distance from west wall / δ_M", title="speed across the current"))
    o.append(f'<text class="mk-t" transform="translate({a.x0-34},{a.y0+95}) rotate(-90)" text-anchor="middle">speed along the wall / peak</text>')
    zc = []
    for s, t in enumerate(TAG):
        d = nc(f"gyre/{t}"); v = d["v"][-1, 0]; j = v.shape[0] // 2; x = d["xh"][:] * 1e3
        prof = v[j].filled(0.0); n = int(6 * DM / (x[1] - x[0])) + 1
        prof = prof / prof[np.argmax(np.abs(prof))]  # cyclonic gyre here: the current runs south
        k0 = int(np.argmax(prof)); neg = np.nonzero(prof[k0:] < 0)[0]  # first reversal after the peak; NaN if none
        k = k0 + int(neg[0]) if neg.size else None
        zc.append(np.interp(0, [-prof[k-1], -prof[k]], [x[k-1], x[k]]) / DM if k else np.nan)
        o.append(a.line(x[:n] / DM, prof[:n], f"mk-l m{s+1}"))
    xs = np.linspace(0, 6, 200); g = np.sqrt(3) * xs / 2
    ps = 1 - np.exp(-xs / 2) * (np.cos(g) + np.sin(g) / np.sqrt(3)); vv = np.gradient(ps, xs)
    o.append(a.line(xs, vv / vv.max(), "mk-ref"))
    return svg(680, 300, "Streamfunction maps for three rotation set-ups and boundary-current profiles for six schemes against Munk",
               "".join(o)) + legend(extra=[("mk-refsw", "Munk formula")]), \
        ("Day 180. Maps: depth-integrated streamfunction, five evenly spaced contours, scheme SADOURNY75_ENERGY for the first two "
         "and SADOURNY75_ENSTRO for the third. Profile: northward speed along the "
         f"middle latitude (the current runs south: the wind makes a cyclonic gyre), scaled by its peak, against Munk's solution with δ_M = (A_h/β)^1/3 = {DM/1e3:.0f} km "
         f"(A_h = {KH:.0f} m² s⁻¹, β = 2 × 10⁻¹¹ m⁻¹ s⁻¹), about {DM/25e3:.0f} grid cells. The check: Munk's northward flow first reverses "
         f"at {2*np.pi/np.sqrt(3):.2f} δ_M from the wall; in the six runs it reverses at " + (f"{np.nanmin(zc):.2f} δ_M in all six. " if f"{np.nanmin(zc):.2f}" == f"{np.nanmax(zc):.2f}" else f"{np.nanmin(zc):.2f}–{np.nanmax(zc):.2f} δ_M. ") +
         "The six schemes agree with each other almost exactly, as expected for smooth viscous flow. "
         "One layer, 80 × 80 cells of 25 km, no-slip walls, SPLIT = False.")


# ---------------------------------------------------------------- §6 jet
def enstrophy(rel, c=None, with_c=False):
    # Z' = 1/2 sum h (q - c)^2 per layer, h = (f+zeta)/q at corners, c = initial thickness-weighted mean q.
    # Conserved whenever sum h q^2, sum h q and sum h are; unlike sum h q^2 it is not swamped by f^2/h.
    # c can be given (a run restarted from another, jet_noise.py); with_c also returns it.
    # Version C: upper layer only. Where the lower layer thins to nothing (h ~ 1e-10 m) its q ~ f/h is huge and
    # f^2/h would swamp everything else.
    d = nc(rel); k = slice(0, 1) if rel.startswith("jetC/") else slice(None)
    q = d["PV"][:, k, :, 1:].filled(np.nan).astype(float); h = (F0 + d["RV"][:, k, :, 1:].filled(0.0)) / q
    if c is None: c = np.nansum(h[0] * q[0], axis=(1, 2)) / np.nansum(h[0], axis=(1, 2))
    z = 0.5 * np.nansum(h * (q - c[None, :, None, None]) ** 2, axis=(1, 2, 3))
    return (z, c) if with_c else z


def energy(rel):
    d = nc(rel, "ocean.stats.nc"); return d["Time"][:], d["En"][:]


def nice(lo, hi):
    st = 10 ** np.floor(np.log10((hi - lo) / 3)); st = next(m * st for m in (1, 2, 5, 10) if (hi - lo) / (m * st) <= 4)
    return [round(v, 6) for v in np.arange(np.ceil(lo / st) * st, hi + 1e-9, st)]


def pct(a): return 100 * (np.asarray(a) / a[0] - 1)


def jet():
    rows = [0, 1, 2]
    if not ok(*[f"jetA/{TAG[s]}" for s in rows]): return None
    d0 = nc("jetA/energy"); nt = d0["time"].shape[0]; times = [0, int(nt * 0.3), int(nt * 0.5), nt - 1]
    days = [float(d0["time"][i]) for i in times]
    fields = {(s, i): nc(f"jetA/{TAG[s]}")["RV"][i, 0].filled(0.0) / F0 for s in rows for i in times}
    m = max(float(np.abs(f).max()) for f in fields.values()); lv = [-0.7 * m, -0.35 * m, -0.1 * m, 0.1 * m, 0.35 * m, 0.7 * m]
    x = d0["xq"][:]; y = d0["yq"][:]; o = []
    for r, s in enumerate(rows):
        o.append(f'<text class="mk-h" x="8" y="{70+r*95}">{SHORT[s]}</text>')
        for c, i in enumerate(times):
            a = Ax(80 + c * 150, 30 + r * 95, 140, 70, (0, 640), (0, 640))
            o.append(a.frame(title=f"day {days[c]:.0f}" if r == 0 else "") + a.contours(x, y, np.asarray(fields[(s, i)]), lv))
    return svg(680, 330, "Upper-layer relative vorticity of the jet for three schemes at four times", "".join(o)) + \
        legend(idx=(), extra=[("mk-cpsw", "anticlockwise spin"), ("mk-cnsw", "clockwise spin")]), \
        (f"Version A. Upper-layer relative vorticity ζ/f, contours at ±10, 35 and 70 % of the largest value "
         f"({m:.2f}). Phillips two-layer jet, x-periodic channel 640 km square, 64 × 64 cells of 10 km, deformation radius "
         "40 km, weak biharmonic viscosity, SPLIT = False. A film from the same output is still to do.")


def ee():
    vers = [("jetA", "A · fine (10 km)"), ("jetB", "B · coarse (40 km)")]
    if not ok(*[f"{v}/{t}" for v, _ in vers for t in TAG]): return None
    vers.append(("jetC", "C · thin layer (10 km)") if ok(*[f"jetC/{t}" for t in TAG]) else (None, "C · thin layer"))
    o = []; lim = {}; T = int(round(float(nc("jetA/energy")["time"][-1])))
    data = {(v, s): (energy(f"{v}/{t}"), enstrophy(f"{v}/{t}"), nc(f"{v}/{t}")["time"][:]) for v, _ in vers if v for s, t in enumerate(TAG)}
    for r in (0, 1):
        vals = np.concatenate([pct(e[1]) if r == 0 else pct(z) for (e, z, _) in data.values()])
        lo, hi = float(vals.min()), float(vals.max()); pad = 0.08 * (hi - lo + 1e-9); lim[r] = (lo - pad, hi + pad)
    for c, (v, nm) in enumerate(vers):
        for r, lab in enumerate(["energy change (%)", "enstrophy change (%)"]):
            a = Ax(80 + c * 200, 30 + r * 170, 170, 120, (0, T), lim[r])
            yt = nice(*lim[r])
            o.append(a.frame(xt=(0, T // 2, T), yt=yt, xlab="days" if r == 1 else "",
                             ylab=lab if c == 0 else "", title=nm if r == 0 else ""))
            if v is None:
                o.append(f'<text class="mk-t" x="{F(a.x0+85)}" y="{F(a.y0+64)}" text-anchor="middle">not run yet</text>'); continue
            for s in range(6):
                (te, en), z, tz = data[(v, s)]
                o.append(a.line(te, pct(en), f"mk-l m{s+1}") if r == 0 else a.line(tz, pct(z), f"mk-l m{s+1}"))
    return svg(680, 380, "Energy and enstrophy change against time, six schemes, versions A, B and C", "".join(o)) + legend(), \
        ("Total energy from MOM6's ocean.stats. Enstrophy is ½∑h(q − q̄)² over corner points, with q̄ the starting mean: it is kept "
         "whenever ½∑h q² is, but is not swamped by the planetary part f²/h. Both as change from the first value. Weak biharmonic viscosity is on in every run, so some loss is expected everywhere: the "
         "comparison is between schemes."
         + (" In C the enstrophy is the upper layer's only: over the ridge the lower layer is 10⁻¹⁰ m thick, and its q, f divided "
            "by that, would swamp everything else." if vers[2][0] else ""))


def split():
    runs = [f"jetS/{t}" for t in TAG] + ["jetS/enstro-sadourny-flip", "jetS/om3like"]
    if not ok(*runs): return None
    t0, _ = energy(runs[0]); T = int(round(float(t0[-1]))); allv = np.concatenate([pct(energy(r)[1]) for r in runs])
    lo, hi = float(allv.min()), float(allv.max()); pad = 0.08 * (hi - lo + 1e-9); yl = (lo - pad, hi + pad)
    yt = nice(*yl)
    a = Ax(80, 30, 240, 150, (0, T), yl); o = [a.frame(xt=(0, T // 2, T), yt=yt, xlab="days", ylab="energy change (%)",
                                                         title="scheme changed, fast solver on")]
    for s, t in enumerate(TAG):
        te, en = energy(f"jetS/{t}"); o.append(a.line(te, pct(en), f"mk-l m{s+1}"))
    b = Ax(410, 30, 240, 150, (0, T), yl); o.append(b.frame(xt=(0, T // 2, T), yt=yt, xlab="days", title="ENSTRO, fast-solver switch changed"))
    e0 = energy("jetS/enstro")[1]; sd = max(float(np.abs(energy(r)[1] / e0 - 1).max()) for r in runs[6:])
    for r, cls in [("jetS/enstro", "mk-l m2"), ("jetS/enstro-sadourny-flip", "mk-l mk-alt"), ("jetS/om3like", "mk-l m5")]:
        te, en = energy(r); o.append(b.line(te, pct(en), cls))
    return svg(680, 250, "Energy change with the fast solver on: scheme changed versus fast-solver switch changed", "".join(o)) + \
        legend(extra=[("mk-altsw", "ENSTRO, SADOURNY = False"), ("mk-sw m5", "ENSTRO + BOUND_CORIOLIS (OM3-like)")]), \
        ("Version A with SPLIT = True, DT = 600 s. Left: the six schemes, fast solver at its default (SADOURNY = True). "
         "Right: SADOURNY75_ENSTRO with SADOURNY flipped, and with BOUND_CORIOLIS on as in ACCESS-OM3. The three lines lie on top "
         f"of each other (largest difference {sd:.0e} of the energy). That is what <a class=\"xref\" href=\"#sec3\">§3</a> predicts here: with a flat floor and constant f, "
         "the fast solver's own q, which is f divided by the total water depth rather than the full layer q (<a href=\"https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_barotropic.F90#L950-L955\">MOM_barotropic.F90</a>), is nearly uniform, so the fast solver's scheme hardly matters. Repeated with f changing "
         "with latitude, or over a ridge where the fast solver's q changes by up to 10 % per cell, the switch and the clamp still change "
         "the energy by less than 10⁻⁵ of itself (see text).")


def table():
    """Rows for the §5 results table: energy change / enstrophy change / speckle at the end of the run, versions A, B, C."""
    def cell(v, t):
        if not ok(f"{v}/{t}"): return "–"
        e = pct(energy(f"{v}/{t}")[1])[-1]; z = pct(enstrophy(f"{v}/{t}"))[-1]
        rv = nc(f"{v}/{t}")["RV"][-1, 0, :, 1:].filled(0.0).astype(float); sm = rv.copy()
        sm[1:-1] = (rv[:-2] + rv[1:-1] + rv[2:]) / 3; sm = (np.roll(sm, 1, 1) + sm + np.roll(sm, -1, 1)) / 3
        sp = float(((rv - sm) ** 2).mean() / (rv ** 2).mean())
        return f"{e:+.2f} % / {z:+.1f} % / {sp:.2f}"
    rows = "".join(f'<tr><td>{s}</td><td>{cell("jetA", t)}</td><td>{cell("jetB", t)}</td><td>{cell("jetC", t)}</td></tr>' for s, t in zip(SCH, TAG))
    return rows


# ---------------------------------------------------------------- rung 1: vorticity balance across the boundary current
def vort_terms(rel, t=-1):
    """Curl of thickness x each momentum-budget term (one layer, so this is the depth-integrated vorticity balance), m s-2.
    Returns x of corners [m], the middle-latitude row of each curl, and delta_M."""
    import re as _re
    d = nc(rel); h = d["h"][t, 0].filled(0.0); dx = float(d["xh"][1] - d["xh"][0]) * 1e3
    hp = np.pad(h, 1, mode="edge")
    hu = 0.5 * (hp[1:-1, :-1] + hp[1:-1, 1:])      # (ny, nx+1) at u-points
    hv = 0.5 * (hp[:-1, 1:-1] + hp[1:, 1:-1])      # (ny+1, nx) at v-points
    g = lambda n: d[n][t, 0].filled(0.0)
    def curl(U, V):
        HU, HV = hu * U, hv * V
        c = np.zeros((HV.shape[0], HU.shape[1]))
        c[1:-1, 1:-1] = (HV[1:-1, 1:] - HV[1:-1, :-1]) / dx - (HU[1:, 1:-1] - HU[:-1, 1:-1]) / dx
        return c
    T = {"beta (Coriolis, f part)": curl(g("CAu") - g("rvxv") - g("gKEu"), g("CAv") - g("rvxu") - g("gKEv")),
         "lateral viscosity": curl(g("diffu"), g("diffv")),
         "wind (via vertical stress)": curl(g("du_dt_visc"), g("dv_dt_visc")),
         "flow carrying its own spin": curl(g("rvxv") + g("gKEu"), g("rvxu") + g("gKEv")),  # MOM6: rvxv is the u-equation term (zeta v)
         "pressure": curl(g("PFu"), g("PFv")),
         "change in time": curl(g("dudt"), g("dvdt"))}
    J = T["lateral viscosity"].shape[0] // 2
    KH = float(_re.search(r"^KH\s*=\s*([^!\s]+)", (where(rel) / "MOM_parameter_doc.all").read_text(), _re.M)[1].replace("E", "e"))
    return d["xq"][:] * 1e3, {k: v[J] for k, v in T.items()}, (KH / BETA) ** (1 / 3), float(d["time"][t])


def vort():
    rel = "gyre/enstro"
    try:
        x, T, dm, day = vort_terms(rel)
    except (IndexError, KeyError, OSError):
        return None
    sel = (x > 0) & (x <= 8 * dm)
    m = max(np.abs(v[sel]).max() for v in T.values())
    a = Ax(80, 30, 420, 230, (0, 8), (-1.1, 1.1)); o = [a.frame(xt=range(0, 9, 2), yt=(-1, -0.5, 0, 0.5, 1),
        xlab="distance from west wall / δ_M", ylab="term / largest term", title="vorticity balance at the middle latitude")]
    for k, (name, v) in enumerate(T.items()):
        o.append(a.line(x[sel] / dm, v[sel] / m, f"mk-l m{k+1}"))
    leg = '<div class="mk-leg">' + "".join(f'<span><i class="mk-sw m{k+1}"></i>{n}</span>' for k, n in enumerate(T)) + "</div>"
    body = svg(680, 300, "Vorticity balance across the western boundary current: beta term against viscosity near the wall, against wind in the interior", "".join(o)) + leg
    cap = (f"Day {day:.0f}, <code>SADOURNY75_ENSTRO</code>. Each line is the curl of thickness × one term of MOM6's momentum budget, "
           "along the middle latitude, scaled by the largest. Munk's theory is a two-way balance: near the wall the β term "
           "(the Coriolis part that comes from \\(f\\) changing with latitude) is balanced by lateral viscosity; out in the interior it "
           "is balanced by the wind. Flow carrying its own spin, pressure and the change in time should all be small. "
           "These are MOM6's own diagnostics (<code>CAu</code>, <code>rvxu</code>, <code>gKEu</code>, <code>diffu</code>, "
           "<code>du_dt_visc</code>, <code>PFu</code>, <code>dudt</code>); the Khatri and Griffies notes explain how they fit together.")
    return body, cap


PICK = {"Three maps": gyre, "Animation": jet, "Energy and enstrophy": ee, "Two small panels": split}


HOW = {'toy': 'Nine runs of the released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 d11a149) on Gadi, one per <code>CORIOLIS_SCHEME</code>, each a single one-second step from the same state: the 8 × 8 tiny ocean described above, <code>BOUND_CORIOLIS</code> off, <code>SPLIT</code> off. The model saved <code>CAu</code>, <code>gKEu</code>, \\(q\\) and the transports at the moment it used them; the panels show <code>CAu − gKEu</code> divided by \\(f v\\). Hand formulas match the model to 4 × 10⁻¹⁶ (rounding) at all 64 points for eight schemes; <code>ROBUST_ENSTRO</code> to 9 × 10⁻¹⁰, with estimated mid-step inputs (see the table). All nine are branches made by the ACCESS Experiment Generator from one YAML file, <code>experiment-generator/toy_all.yaml</code> in <a href="https://github.com/chrisb13/mom6-coriolis-configs">mom6-coriolis-configs</a>, each changing only <code>CORIOLIS_SCHEME</code>, and run together with Payu (18 Nov); they are bit-for-bit identical to earlier runs of the same settings. Scripts in <a href="#appB">Appendix B</a>.', 'run': 'Runs of the released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 d11a149) on Gadi (normalsr), generated by the ACCESS Experiment Generator from a base configuration and a sweep YAML file, and run with Payu: <code>experiment-generator/gyre_schemes.yaml</code> for the gyre, <code>experiment-generator/jet.yaml</code> for the jet, both in <a href="https://github.com/chrisb13/mom6-coriolis-configs">mom6-coriolis-configs</a>. Figures are drawn by <code>scripts/real.py</code> straight from the saved output. 19 of the 20 jet runs are bit-for-bit identical to a first, hand-built set (the 20th, <code>ROBUST_ENSTRO</code> in version B, differs by one rounding unit, from a different processor layout). The gyre runs shown use 8 times the viscosity of that first set and have no hand-built twin. Run list in <a href="#sec7">§7</a>, scripts in <a href="#appB">Appendix B</a>.'}


def howbox(k):
    return f'<details class="cdet"><summary>How this was made</summary><p>{HOW[k]}</p></details>'


def fig(t):
    fn = next((f for k, f in PICK.items() if k in t), None)
    if fn is None: return None
    try:
        r = fn()
    except Exception as e:  # missing or partial output: fall back to the mock-up
        print("real.fig fallback:", t[:30], repr(e)); return None
    if r is None: return None
    body, cap = r
    html = (f'<div class="fig figsvg"><div class="mockbadge realbadge">Model output · MOM6 release build via Experiment Generator + Payu, Gadi, 13 Nov</div>{body}'
            f'<p class="mockcap">{cap}</p>{howbox("run")}</div>')
    if fn is gyre:
        v = vort()
        if v:
            html += (f'<div class="fig figsvg"><div class="mockbadge realbadge">Model output · MOM6 release build via Experiment Generator + Payu, Gadi, 13 Nov</div>'
                     f'{v[0]}<p class="mockcap">{v[1]}</p>{howbox("run")}</div>')
    return html


# ---------------------------------------------------------------- §3 toy: one panel per scheme
def toy_panels():
    """All toy runs that exist: the six fixed-recipe schemes, then the WENO family (model output only, no hand formula).
    Caption says only what is shown (Chris, 18 Nov); the interpretation is a paragraph after the figure."""
    WENO = [("WENOVI3RD_PV_ENSTRO", "WENO 3rd"), ("WENOVI5TH_PV_ENSTRO", "WENO 5th"), ("WENOVI7TH_PV_ENSTRO", "WENO 7th")]
    runs = list(zip(SCH, SHORT)) + [(s, n) for s, n in WENO if (paths.toy(s) / "toy.nc").exists()]
    vals = {}
    for s, _ in runs:
        with netCDF4.Dataset(paths.toy(s) / "toy.nc") as d:
            c = np.array(d["CAu"][-1, 0], float) - np.array(d["gKEu"][-1, 0], float)
        vals[s] = c[:, 1:] / 1e-5  # drop the periodic copy I=0; scale by f v
    dev = max(abs(v - 1).max() for v in vals.values())
    cs, o = 13, []
    nrow = (len(runs) + 2) // 3
    for k, (s, name) in enumerate(runs):
        x0, y0 = 20 + (k % 3) * 225, 30 + (k // 3) * 150
        o.append(f'<text class="mk-h" x="{x0}" y="{y0-8}">{name}</text>')
        v = vals[s]
        for j in range(8):
            for i in range(8):
                e = v[j, i] - 1; cls = "tp-hi" if e > 0 else "tp-lo"
                o.append(f'<rect class="{cls}" fill-opacity="{TP_OP[tp_bin(e)]:.2f}" x="{x0+i*cs}" y="{y0+(7-j)*cs}" width="{cs}" height="{cs}"/>')
        o.append(f'<rect class="mk-frame" x="{x0}" y="{y0}" width="{8*cs}" height="{8*cs}"/>')
        o.append(f'<line class="tp-q" x1="{x0+4*cs}" y1="{y0}" x2="{x0+4*cs}" y2="{y0+8*cs}"/>'
                 f'<line class="tp-q" x1="{x0}" y1="{y0+4*cs}" x2="{x0+8*cs}" y2="{y0+4*cs}"/>')
        o.append(f'<rect class="tp-zoom" x="{x0+2*cs}" y="{y0+3*cs}" width="{4*cs}" height="{3*cs}"/>')
        o.append(f'<rect class="tp-ring" x="{x0+3*cs}" y="{y0+4*cs}" width="{cs}" height="{cs}"/>')
        if k % 3 == 0:
            o += [f'<text class="tp-tk" x="{x0-3}" y="{y0+(8-jj)*cs+cs/2+3}" text-anchor="end">{jj}</text>' for jj in (1, 4, 5, 8)]
        if k + 3 >= len(runs):
            o += [f'<text class="tp-tk" x="{x0+(ii-1)*cs+cs/2}" y="{y0+8*cs+10}" text-anchor="middle">{ii}</text>' for ii in (1, 4, 5, 8)]
        lo, hi = v.min(), v.max()
        o.append(f'<text class="mk-t" x="{x0+8*cs+8}" y="{y0+20}">range</text>'
                 f'<text class="mk-t" x="{x0+8*cs+8}" y="{y0+36}">{lo:.4f}</text><text class="mk-t" x="{x0+8*cs+8}" y="{y0+52}">to {hi:.4f}</text>'
                 f'<text class="mk-t" x="{x0+8*cs+8}" y="{y0+76}">worked point:</text><text class="mk-h" x="{x0+8*cs+8}" y="{y0+92}">{v[3,3]:.4f}</text>')
    body = svg(680, 30 + nrow * 150, "Coriolis acceleration divided by f v at all 64 u-points of the toy ocean, one panel per scheme", "".join(o))
    pc = dev * 100
    # discrete key: eleven swatches (5 blue, white, 5 orange) with the class edges as tick labels
    W_, X0 = 30, 26
    cells = [("tp-lo", TP_OP[k]) for k in range(5, 0, -1)] + [("zero", 0)] + [("tp-hi", TP_OP[k]) for k in range(1, 6)]
    kb = []
    for n, (cls, op) in enumerate(cells):
        x = X0 + n * W_
        if cls == "zero":
            kb.append(f'<rect class="tp-z" x="{x}" y="16" width="{W_}" height="14"/>')
        else:
            kb.append(f'<rect class="{cls}" fill-opacity="{op:.2f}" x="{x}" y="16" width="{W_}" height="14"/>')
    kb.append(f'<rect class="tp-barr" fill="none" x="{X0}" y="16" width="{11*W_}" height="14"/>')
    ticks = ["20", "10", "5", "2.5", None, None, "2.5", "5", "10", "20"]
    for n, t in enumerate(ticks):
        if t is None:
            continue
        x = X0 + (n + 1) * W_
        sign = "−" if n < 5 else "+"
        kb.append(f'<line class="tp-tick" x1="{x}" y1="30" x2="{x}" y2="34"/>'
                  f'<text class="mk-t" x="{x}" y="45" text-anchor="middle">{sign}{t}</text>')
    kb.append(f'<text class="mk-t" x="{X0 + 5.5*W_}" y="45" text-anchor="middle">exact</text>'
              f'<text class="mk-t" x="{X0}" y="11">too small (%)</text>'
              f'<text class="mk-t" x="{X0 + 11*W_}" y="11" text-anchor="end">too large (%)</text>')
    bar = (f'<svg width="{2*X0 + 11*W_}" height="50" viewBox="0 0 {2*X0 + 11*W_} 50" role="img" '
           'aria-label="Colour key: five shades of blue for too small and five of orange for too large, with edges at 2.5, 5, 10 and 20 per cent; white is exact">'
           + "".join(kb) + '</svg>')
    pc = dev * 100
    mini = lambda inner: f'<svg width="22" height="14" viewBox="0 0 22 14" aria-hidden="true">{inner}</svg>'
    key = ('<div class="mk-leg tp-key">'
           f'<span>{bar}</span>'
           f'<span>{mini(KL)}edge between thickness blocks</span>'
           f'<span>{mini(KZ)}the block enlarged in the <a href="#toyanim">two-orders figure</a> above</span>'
           f'<span>{mini(KR)}the worked <i>u</i>-point</span></div>')
    nW = sum(s.startswith("WENO") for s, _ in runs)
    wnote = ' The WENO rows of the table above check these panels against hand formulas.' if nW else ''
    cap = ('<p class="mockcap">Each panel is one scheme\'s Coriolis acceleration (<code>CAu − gKEu</code>) at all 64 <i>u</i>-points '
           'of the toy ocean after one step from the starting state, divided by the exact answer \\(f v\\). Colour shows the '
           'departure from \\(f v\\) in five steps each way (key above): white is exact, orange too large, blue too small. Beside each panel: '
           'the range over the 64 points and the value at the worked point (the black square). The grid is drawn as in the starting-state '
           'figure, north up, with \\(i\\) and \\(j\\) from 1 to 8; each square is the <i>u</i>-point on the east face of its cell.'
           + wnote + '</p>')
    def rng(s):
        v = vals[s]; return v.min(), v.max(), v[3, 3]
    def num(s):
        lo, hi, w = rng(s)
        if abs(hi - lo) < 5e-5:
            return f"<b>{w:.4f}</b> everywhere"
        return f"<b>{w:.4f}</b> at the worked point; {lo:.4f} to {hi:.4f} over all 64 points"
    TXT = {
        "SADOURNY75_ENERGY": "Exact: each corner's q meets only its own transports.",
        "SADOURNY75_ENSTRO": "Off only in whole rows, beside a north–south thickness step (j = 4|5, and 8|1 where the ocean "
                             "wraps round). There the corners above and below have different q, so the gap "
                             "¼ (q₁ − q₂)(V₁ − V₂) from the <a href=\"#toyanim\">two-orders figure</a> is not zero.",
        "ARAKAWA_HSU90": "Off in rows and columns too: it also uses the corners to the east and west.",
        "ARAKAWA_LAMB81": "The same pattern as Arakawa–Hsu, larger; its extra east–west term is zero here because u = 0.",
        "ARAKAWA_LAMB_BLEND": "Identical to Arakawa–Lamb: no cell's thickness ratio exceeds 3:1, so the blend picks it fully.",
        "ROBUST_ENSTRO": "Exact in this set-up.",
        "WENOVI3RD_PV_ENSTRO": "Off in the rows beside the thickness steps, by more than any fixed-recipe scheme; it takes q from the upstream "
                               "(here southern) side, weighted by how smooth q is.",
        "WENOVI5TH_PV_ENSTRO": "Similar to 3rd order, with a wider stencil.",
        "WENOVI7TH_PV_ENSTRO": "The largest single departure (+25 %), at the wrap-round step.",
    }
    items = "".join(f'<li><b>{name}</b> (<code>{s}</code>): {num(s)}. {TXT[s]}</li>' for s, name in runs)
    interp = ('<p>What the panels show, scheme by scheme (values in units of \\(f v\\), so 1 is exact):</p><ul class="tp-res">'
              + items + '</ul>'
              + ('<p>A single step across sharp thickness jumps is a hard test for the WENO schemes, which are built to '
                 'reconstruct smooth fields, so their numbers here say little about a real ocean.</p>'
                 if any(s.startswith("WENO") for s, _ in runs) else ''))
    return (f'<div class="fig figsvg"><div class="mockbadge realbadge">Model output · every toy run</div>{key}{body}'
            + cap + howbox('toy') + '</div>' + interp)


KL = '<line class="tp-q" x1="2" y1="7" x2="20" y2="7"/>'
KZ = '<rect class="tp-zoom" x="2" y="2" width="18" height="10"/>'
KR = '<rect class="tp-ring" x="6" y="2" width="10" height="10"/>'
WENO_INTERP = (" The three WENO schemes take \\(q\\) from the upstream side of each face, here the south, with weights that "
               "depend on how smooth \\(q\\) is. In this toy they are off by the most, 9 to 25 %, again only in the rows beside "
               "the thickness steps. A single step across sharp jumps is a hard test for a method built to reconstruct smooth "
               "fields, so this says little about how they behave in a real ocean.")

TP_EDGES = (0.0005, 0.025, 0.05, 0.10, 0.20)          # |departure| class edges (fraction of f v); below the first = exact
TP_OP = (0.0, 0.18, 0.36, 0.56, 0.78, 1.0)             # fill opacity per class


def tp_bin(e):
    a = abs(e)
    return sum(a >= x for x in TP_EDGES)
