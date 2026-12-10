"""§6 global 25 km: SADOURNY75_ENERGY against SADOURNY75_ENSTRO and two noise members, ACCESS-OM3 MC_25km_jra_ryf.

Runs: the ENSTRO control is the original 25 km RYF run (paths.OM3_25KM_CONTROL, output020-024 = 1920-1924). The other
three branch from its restart019 (1 Jan 1920) and are found as paths.OM3_25KM_ARCHIVE/om3_25km_ryf-{energy,noise1,noise2}
(experiment-generator/om3_25km_ryf.yaml in mom6-coriolis-configs): energy changes only CORIOLIS_SCHEME; noise1/2 add
N(0, 1e-6 degC) to the restart's temperature (seeds 1, 2). A one-month rerun of the control from restart019 matched the
original bit for bit (ocean.stats and the January diagnostics), so differences are due to the branch change alone.

These runs do not save daily SSH or surface velocity, so the measures differ from tasman_compare.py:
  KE      yearly mean of whole-ocean kinetic energy, all depths (J, sum over layers of ocean.stats.nc KE; not En,
          which adds the available potential energy)
  KE_band the same by depth band (kestats.BANDS)
  ske     yearly area mean of 0.5 * speed**2 from the daily surface speed (surface kinetic energy, m2 s-2)
  sshvar  yearly area mean of SSH variance about that year's mean, mean(zossq) - mean(zos)**2 from monthly
          zos and zossq (cm2): within-month plus month-to-month variability, mostly eddies
  rms_sst area-weighted RMS difference of daily SST (degC) between member pairs, every 5th day (how fast runs diverge)
  maps    area-weighted RMS difference of time-mean SSH (cm, area mean removed) and of SSH std (cm) between pairs
Writes ../data/om3_25km.json. With --quicklook DIR also maps of the differences as PNG (not used by the page).

Usage: HDF5_USE_FILE_LOCKING=FALSE python om3_25km_compare.py [--quicklook DIR] [--stats-only]
--stats-only refreshes only KE and KE_band in an existing ../data/om3_25km.json (seconds).
Reads about 2.5 GB per member and year (daily speed); run it in a batch job.
"""
import argparse, glob, json, sys
from pathlib import Path
import numpy as np
import netCDF4 as nc
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
import kestats

MEM = ["enstro", "energy", "noise1", "noise2"]
PAIRS = [("energy", "enstro"), ("noise1", "enstro"), ("noise2", "enstro"), ("noise1", "noise2"),
         ("energy", "noise1"), ("energy", "noise2")]
YEAR0 = 1920
STEP = 5                         # every 5th day for the SST divergence


def outdir(m, y):
    if m == "enstro":
        return paths.OM3_25KM_CONTROL / f"output{y - 1900:03d}"
    return paths.OM3_25KM_ARCHIVE / f"om3_25km_ryf-{m}" / f"output{y - YEAR0:03d}"


def f(m, y, kind):
    return outdir(m, y) / f"access-om3.mom6.2d.{kind}.{y}.nc"


def complete(m, y):
    return all(f(m, y, k).exists() for k in ("speed.1day.mean", "tos.1day.mean", "zos.1mon.mean", "zossq.1mon.mean")) \
        and (outdir(m, y) / "ocean.stats").exists()


def ke_year(m, y):
    """Whole-ocean KE and KE by depth band, yearly mean over the segment (one model year per segment; the first stamp,
    the state at the end of the previous year, is left out by kestats.by_year)."""
    by = kestats.by_year([outdir(m, y) / "ocean.stats.nc"], kestats_day0)
    return by[y]


kestats_day0 = 693135            # 1900-01-01 in the model's no-leap day count


def stats_only():
    J = json.loads((paths.DATA / "om3_25km.json").read_text())
    J.pop("En", None)
    J["KE"] = {m: [] for m in MEM}; J["KE_band"] = {"bands": kestats.BAND_NAMES, **{m: [] for m in MEM}}
    for y in J["years"]:
        for m in MEM:
            t, b = ke_year(m, y); J["KE"][m].append(t); J["KE_band"][m].append(b)
    (paths.DATA / "om3_25km.json").write_text(json.dumps(J, indent=1))
    print("refreshed KE in", paths.DATA / "om3_25km.json")


def var(path, v, t=None):
    with nc.Dataset(path) as d:
        x = d[v][t] if t is not None else d[v][:]
        return np.ma.filled(x.astype("f8"), 0.0)


def analyse(quicklook=None):
    years = []
    for y in range(YEAR0, YEAR0 + 50):
        if not all(complete(m, y) for m in MEM):
            break
        years.append(y)
    print(f"{len(years)} complete years in all members: {years[0]}-{years[-1]}", flush=True)
    with nc.Dataset(paths.OM3_25KM_CONTROL / "output020/access-om3.mom6.static.nc") as s:
        area = np.ma.filled(s["areacello"][:].astype("f8"), 0) * (np.ma.filled(s["wet"][:], 0) > 0)
        lon = np.ma.filled(s["geolon"][:].astype("f8"), np.nan); lat = np.ma.filled(s["geolat"][:].astype("f8"), np.nan)
    W = area / area.sum(); wet = area > 0
    def wmean(x): return float((x * W).sum())
    def wrms(x, demean=False):
        if demean: x = x - wmean(x)
        return float(np.sqrt((x * x * W).sum()))

    out = {"years": years, "members": MEM, "KE": {m: [] for m in MEM},
           "KE_band": {"bands": kestats.BAND_NAMES, **{m: [] for m in MEM}}, "ske": {m: [] for m in MEM},
           "sshvar": {m: [] for m in MEM}, "rms_sst": {"day": [], **{f"{p}-{q}": [] for p, q in PAIRS}}, "maps": {}}
    zm = {m: [] for m in MEM}; zs = {m: [] for m in MEM}       # yearly mean SSH and SSH std maps
    for i, y in enumerate(years):
        for m in MEM:
            t, b = ke_year(m, y); out["KE"][m].append(t); out["KE_band"][m].append(b)
            zos = var(f(m, y, "zos.1mon.mean"), "zos"); zsq = var(f(m, y, "zossq.1mon.mean"), "zossq")
            mz = zos.mean(0); vz = np.maximum(zsq.mean(0) - mz ** 2, 0) * wet
            zm[m].append(mz); zs[m].append(np.sqrt(vz))
            out["sshvar"][m].append(1e4 * wmean(vz))
            with nc.Dataset(f(m, y, "speed.1day.mean")) as d:
                n = d["speed"].shape[0]; ke = 0.0
                for t0 in range(0, n, 31):
                    s = np.ma.filled(d["speed"][t0:t0 + 31].astype("f8"), 0.0)
                    ke += (0.5 * s * s * W).sum()
            out["ske"][m].append(float(ke / n))
            print(" ", y, m, flush=True)
        sst = {}
        for m in MEM:
            with nc.Dataset(f(m, y, "tos.1day.mean")) as d:
                sst[m] = np.ma.filled(d["tos"][::STEP].astype("f8"), 0.0) * wet
        out["rms_sst"]["day"] += [i * 365 + k for k in range(0, 365, STEP)]
        for p, q in PAIRS:
            out["rms_sst"][f"{p}-{q}"] += [round(float(np.sqrt((((sst[p][k] - sst[q][k]) ** 2) * W).sum())), 5)
                                           for k in range(sst[p].shape[0])]
        del sst
    for wn, wy in [("all", years), ("last2", years[-2:])]:
        k = [years.index(y) for y in wy]
        M = {m: np.mean([zm[m][j] for j in k], 0) for m in MEM}
        S = {m: np.mean([zs[m][j] for j in k], 0) for m in MEM}
        out["maps"][wn] = {"years": wy,
                           "ssh_cm": {f"{p}-{q}": 100 * wrms((M[p] - M[q]) * wet, True) for p, q in PAIRS},
                           "sshstd_cm": {f"{p}-{q}": 100 * wrms((S[p] - S[q]) * wet) for p, q in PAIRS}}
    paths.DATA.mkdir(parents=True, exist_ok=True)
    (paths.DATA / "om3_25km.json").write_text(json.dumps(out, indent=1))
    print("wrote", paths.DATA / "om3_25km.json")

    if quicklook:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        M = {m: np.mean(zm[m], 0) for m in MEM}; S = {m: np.mean(zs[m], 0) for m in MEM}
        mk = lambda x: np.ma.masked_where(~wet, x)
        fig, axs = plt.subplots(2, 4, figsize=(18, 7), constrained_layout=True)
        axs[0][0].imshow(mk(100 * S["enstro"]), origin="lower", vmin=0, vmax=30); axs[0][0].set_title("enstro SSH std (cm)")
        axs[1][0].imshow(mk(M["enstro"] - wmean(M["enstro"])), origin="lower", cmap="RdBu_r", vmin=-1.5, vmax=1.5)
        axs[1][0].set_title("enstro mean SSH (m)")
        for k, m in enumerate(MEM[1:]):
            axs[0][k + 1].imshow(mk(100 * (S[m] - S["enstro"])), origin="lower", cmap="RdBu_r", vmin=-5, vmax=5)
            axs[0][k + 1].set_title(f"SSH std {m} - enstro (cm)")
            x = M[m] - M["enstro"]
            axs[1][k + 1].imshow(mk(100 * (x - wmean(x))), origin="lower", cmap="RdBu_r", vmin=-5, vmax=5)
            axs[1][k + 1].set_title(f"mean SSH {m} - enstro (cm)")
        for ax in axs.flat:
            ax.set_facecolor("#cfcfcf"); ax.set_xticks([]); ax.set_yticks([])
        fig.suptitle(f"ACCESS-OM3 25 km: means over {years[0]}-{years[-1]} (model grid, not a map projection)")
        Path(quicklook).mkdir(parents=True, exist_ok=True)
        fig.savefig(Path(quicklook) / "om3_25km_maps.png", dpi=80); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quicklook")
    ap.add_argument("--stats-only", action="store_true")
    a = ap.parse_args()
    stats_only() if a.stats_only else analyse(a.quicklook)
