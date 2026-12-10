"""§6 global 25 km, by region: where does ENERGY's kinetic energy differ from ENSTRO's? (written with Claude Code, 2026-12-03)

Same runs as om3_25km_compare.py. Two steps:

  maps   per member and year, three annual-mean maps on the model grid, saved as MAPDIR/<member>_<year>.npz:
           kez   whole-depth kinetic energy, sum over z of KE * thkcello from monthly KE+z and thkcello+z (m3 s-2).
                 MOM6's KE diagnostic is averaged online over every time step, so it includes the eddies; this is the
                 map behind the KE in ocean.stats.nc (whose En adds the available potential energy). Its global
                 change (-2.0 to -1.5 %) matches the sum of ocean.stats.nc KE.
           ske   surface kinetic energy, 0.5 * mean(speed**2) from the daily surface speed (m2 s-2)
           eke   surface eddy kinetic energy, ske - 0.5 * |annual-mean surface velocity|**2, the velocity from the top
                 level of monthly uo+z, vo+z averaged onto h points (m2 s-2). Daily deviations about the year's mean, as
                 in tasman_compare.py (which had daily u, v; here the mean-flow part comes from monthly means).
  stats  area means of each map over named regions, per member and year, and percentages against ENSTRO; also an
         "eddy-rich" region = the 10 % of ocean area with the highest ENSTRO surface EKE (1920-1924 mean).
         Writes ../data/om3_25km_regional.json, and ../data/om3_25km_regional_map.json: each branch against ENSTRO on
         2-degree cells, 1922-1924 (the map in figure 22, drawn by om3_25km.py). --quicklook DIR also writes PNG maps
         of the ENERGY - ENSTRO difference.

Usage: HDF5_USE_FILE_LOCKING=FALSE python om3_25km_regional.py maps MAPDIR [--procs 3]
       python om3_25km_regional.py stats MAPDIR [--quicklook DIR]
Reads about 6 GB per member and year (120 GB in all).
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import netCDF4 as nc
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
from om3_25km_compare import MEM, YEAR0, outdir

YEARS = list(range(YEAR0, YEAR0 + 5))
# lon in degrees east 0-360, lat; the Tasman box is the regional model's domain
REGIONS = {
    "global":        None,
    "tasman":        (145, 180, -48, -25),
    "eac_extension": (145, 165, -40, -28),
    "gulf_stream":   (280, 320, 30, 45),
    "kuroshio":      (140, 180, 30, 45),
    "agulhas":       (10, 40, -45, -33),
    "southern_ocean": (0, 360, -65, -40),
    "tropics":       (0, 360, -15, 15),
}


def fn(m, y, kind):
    return outdir(m, y) / f"access-om3.mom6.{kind}.{y}.nc"


def one(task):
    m, y, mapdir = task
    out = Path(mapdir) / f"{m}_{y}.npz"
    if out.exists():
        return str(out)
    with nc.Dataset(fn(m, y, "3d.KE+z.1mon.mean")) as dk, nc.Dataset(fn(m, y, "3d.thkcello+z.1mon.mean")) as dt:
        nt = dk["KE"].shape[0]
        kez = 0.0
        for t in range(nt):
            ke = np.ma.filled(dk["KE"][t].astype("f8"), 0.0)
            th = np.ma.filled(dt["thkcello"][t].astype("f8"), 0.0)
            kez = kez + (ke * th).sum(0)
        kez = kez / nt
    with nc.Dataset(fn(m, y, "2d.speed.1day.mean")) as d:
        n = d["speed"].shape[0]; s2 = 0.0
        for t0 in range(0, n, 31):
            s = np.ma.filled(d["speed"][t0:t0 + 31].astype("f8"), 0.0)
            s2 = s2 + (s * s).sum(0)
        ske = 0.5 * s2 / n
    with nc.Dataset(fn(m, y, "3d.uo+z.1mon.mean")) as du, nc.Dataset(fn(m, y, "3d.vo+z.1mon.mean")) as dv:
        u = np.ma.filled(du["uo"][:, 0].astype("f8"), 0.0).mean(0)       # (yh, xq): east faces
        v = np.ma.filled(dv["vo"][:, 0].astype("f8"), 0.0).mean(0)       # (yq, xh): north faces
    # onto h points: average the two faces (symmetric memory: xq, yq have one more point than xh, yh)
    if u.shape[1] == ske.shape[1] + 1:
        uh = 0.5 * (u[:, :-1] + u[:, 1:])
    else:
        uh = 0.5 * (u + np.roll(u, 1, axis=1))
    if v.shape[0] == ske.shape[0] + 1:
        vh = 0.5 * (v[:-1] + v[1:])
    else:
        vh = 0.5 * (v + np.vstack([v[:1] * 0, v[:-1]]))
    eke = ske - 0.5 * (uh ** 2 + vh ** 2)
    np.savez_compressed(out, kez=kez.astype("f4"), ske=ske.astype("f4"), eke=eke.astype("f4"))
    return str(out)


def maps(mapdir, procs):
    Path(mapdir).mkdir(parents=True, exist_ok=True)
    tasks = [(m, y, mapdir) for y in YEARS for m in MEM]
    if procs > 1:
        from multiprocessing import Pool
        with Pool(procs) as p:
            for r in p.imap_unordered(one, tasks):
                print(r, flush=True)
    else:
        for t in tasks:
            print(one(t), flush=True)


def grid():
    with nc.Dataset(outdir("energy", YEAR0) / "access-om3.mom6.static.nc") as s:
        lon = np.ma.filled(s["geolon"][:].astype("f8"), np.nan) % 360
        lat = np.ma.filled(s["geolat"][:].astype("f8"), np.nan)
        area = np.ma.filled(s["areacello"][:].astype("f8"), 0.0)
        wet = np.ma.filled(s["wet"][:].astype("f8"), 0.0) > 0
    return lon, lat, area * wet, wet


MAP_DEG = 2                 # cell size of the map drawn on the page (figure 22)
MAP_YEARS = YEARS[2:]       # 1922-1924: the nudged copies take ~1.7 years to drift apart, so earlier years understate chance


def coarse_map(M, lon, lat, A):
    """Whole-depth kinetic energy of each branch against ENSTRO, % per MAP_DEG-degree cell (area sums of the
    MAP_YEARS-mean maps, binned by cell-centre lon/lat), -> ../data/om3_25km_regional_map.json. Land: null."""
    nj, ni = 180 // MAP_DEG, 360 // MAP_DEG
    ok = (A > 0) & np.isfinite(lon) & np.isfinite(lat)
    j = np.clip(((np.nan_to_num(lat) + 90) // MAP_DEG).astype(int), 0, nj - 1)
    i = np.clip((np.nan_to_num(lon) // MAP_DEG).astype(int), 0, ni - 1)
    idx = (j * ni + i)[ok]
    S = {m: np.bincount(idx, (np.mean([M[(m, y)]["kez"].astype("f8") for y in MAP_YEARS], 0) * A)[ok], nj * ni)
         for m in MEM}
    W = np.bincount(idx, A[ok], nj * ni)
    rows = np.nonzero(W.reshape(nj, ni).sum(1) > 0)[0]
    out = {"years": MAP_YEARS, "deg": MAP_DEG, "lat0": int(-90 + MAP_DEG * rows[0]), "lon0": 0,
           "what": "100 * (member / ENSTRO - 1) of whole-depth kinetic energy summed over each cell, rows south to north",
           "frac_abs_gt5": {}, "frac_lt_m5": {}, "frac_gt_p5": {}}
    clat = (np.arange(nj * ni) // ni) * MAP_DEG - 90 + MAP_DEG / 2                    # cell-centre latitude
    so = REGIONS["southern_ocean"]
    for m in MEM[1:]:
        with np.errstate(invalid="ignore", divide="ignore"):
            p = 100 * (S[m] / S["enstro"] - 1)
        good = (W > 0) & np.isfinite(p)
        share = lambda mk, g=good: float(W[g & mk].sum() / W[g].sum())                 # share of ocean area
        out["frac_abs_gt5"][m] = share(np.abs(p) > 5)
        for k, sel in (("global", good), ("southern_ocean", good & (clat > so[2]) & (clat < so[3]))):
            out["frac_lt_m5"].setdefault(k, {})[m] = share(p < -5, sel)
            out["frac_gt_p5"].setdefault(k, {})[m] = share(p > 5, sel)
        if m != "noise2":       # the page draws ENERGY and one copy; the second copy only adds its area share
            g = np.where(good, np.round(p), np.nan).reshape(nj, ni)[rows[0]:rows[-1] + 1]
            out[m] = [[None if np.isnan(v) else int(v) for v in r] for r in g]
    dst = Path(__file__).resolve().parent.parent / "data" / "om3_25km_regional_map.json"
    dst.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", dst)


def stats(mapdir, quicklook=None):
    lon, lat, A, wet = grid()
    M = {(m, y): dict(np.load(Path(mapdir) / f"{m}_{y}.npz")) for m in MEM for y in YEARS}
    eke_c = np.mean([M[("enstro", y)]["eke"] for y in YEARS], 0)
    thr = None
    if True:   # eddy-rich: top 10 % of ocean area by ENSTRO surface EKE
        o = np.argsort(eke_c[wet])[::-1]
        cum = np.cumsum(A[wet][o]) / A[wet].sum()
        thr = float(eke_c[wet][o][np.searchsorted(cum, 0.10)])
    masks = {}
    for r, b in REGIONS.items():
        masks[r] = wet.copy() if b is None else wet & (lon >= b[0]) & (lon <= b[1]) & (lat >= b[2]) & (lat <= b[3])
    masks["eddy_rich"] = wet & (eke_c >= thr)
    masks["eddy_poor"] = wet & (eke_c < thr)
    out = {"years": YEARS, "members": MEM, "regions": {}, "eddy_rich_threshold_m2s2": thr,
           "boxes": {k: v for k, v in REGIONS.items()}}
    for r, mk in masks.items():
        w = A * mk; w = w / w.sum()
        R = {"area_frac": float((A * mk).sum() / A.sum())}
        for k in ("kez", "ske", "eke"):
            val = {m: [float((M[(m, y)][k] * w).sum()) for y in YEARS] for m in MEM}
            R[k] = {"mean": val,
                    "pct": {m: [100 * (a / b - 1) for a, b in zip(val[m], val["enstro"])] for m in MEM if m != "enstro"}}
            # share of the global ENERGY-ENSTRO difference that sits in this region (5-year mean, area-integrated)
            d = np.mean([M[("energy", y)][k] - M[("enstro", y)][k] for y in YEARS], 0)
            dg = (d * A * wet).sum()
            R[k]["share_of_global_diff"] = float((d * A * mk).sum() / dg) if dg != 0 else None
        out["regions"][r] = R
    dst = Path(__file__).resolve().parent.parent / "data" / "om3_25km_regional.json"
    dst.write_text(json.dumps(out, indent=1))
    print("wrote", dst)
    coarse_map(M, lon, lat, A)
    if quicklook:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        Path(quicklook).mkdir(parents=True, exist_ok=True)
        fig, axs = plt.subplots(3, 2, figsize=(14, 12))
        for i, k in enumerate(("kez", "ske", "eke")):
            c = np.mean([M[("enstro", y)][k] for y in YEARS], 0)
            e = np.mean([M[("energy", y)][k] for y in YEARS], 0)
            n1 = np.mean([M[("noise1", y)][k] for y in YEARS], 0)
            mk = lambda x: np.where(wet, x, np.nan)
            axs[i][0].pcolormesh(mk(np.log10(np.maximum(c, 1e-6))), shading="auto")
            axs[i][0].set_title(f"ENSTRO log10 {k}")
            p = mk(100 * (e - c) / np.maximum(c, np.nanpercentile(c[wet], 5)))
            axs[i][1].pcolormesh(p, cmap="RdBu_r", vmin=-30, vmax=30, shading="auto")
            axs[i][1].set_title(f"ENERGY vs ENSTRO {k}, % (5-yr means)")
        fig.savefig(Path(quicklook) / "om3_25km_regional.png", dpi=80)
        print("wrote", Path(quicklook) / "om3_25km_regional.png")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=["maps", "stats"])
    a.add_argument("mapdir")
    a.add_argument("--procs", type=int, default=1)
    a.add_argument("--quicklook")
    o = a.parse_args()
    maps(o.mapdir, o.procs) if o.step == "maps" else stats(o.mapdir, o.quicklook)
