"""Compare the three 100 km ACCESS-OM3 RYF runs (ENERGY, ENSTRO, AH90), 2 years each.

Outputs (../data/om3_100km/): ke.json (global KE time series from ocean.stats),
summary.json (scalar comparisons), maps.png (year-2 mean surface speed + differences).
Run: HDF5_USE_FILE_LOCKING=FALSE python om3_100km.py   (runs found through paths.py)
"""
import json, re, sys
from pathlib import Path
import numpy as np
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import paths
ARC = paths.ARCHIVE
RUNS = {"SADOURNY75_ENERGY": "om3_100km-om3-energy", "SADOURNY75_ENSTRO": "om3_100km-om3-enstro",
        "ARAKAWA_HSU90": "om3_100km-om3-ah90"}
OUT = paths.DATA / "om3_100km"
OUT.mkdir(exist_ok=True)
pat = re.compile(r"^\s*\d+,\s*([\d.]+),.*En\s+([-\dE.+]+),\s*CFL\s+([\d.]+)")


def stats(run):
    t, en, cfl = [], [], []
    for seg in ("output000", "output001"):
        for line in open(ARC / run / seg / "ocean.stats"):
            m = pat.match(line)
            if m:
                t.append(float(m[1])); en.append(float(m[2])); cfl.append(float(m[3]))
    t = np.array(t); return (t - t[0]) / 365.0, np.array(en), np.array(cfl)


def ymean(run, var, freq="1mon.mean"):
    f = ARC / run / "output001" / f"access-om3.mom6.2d.{var}.{freq}.1901.nc"
    ds = xr.open_dataset(f, decode_timedelta=False)
    w = ds["average_DT"]  # month length: weight months by duration, not equally
    return ds[var].weighted(w).mean("time")


static = xr.open_dataset(ARC / RUNS["SADOURNY75_ENERGY"] / "output001/access-om3.mom6.static.nc")
area = static["areacello"].fillna(0).values
lon, lat = static["xh"].values, static["yh"].values  # nominal coords (geolon has NaN on land)

ke, summ, spd = {}, {}, {}
for name, run in RUNS.items():
    yr, en, cfl = stats(run)
    ke[name] = {"yr": yr[::5].round(4).tolist(), "En": en[::5].tolist()}
    s = ymean(run, "speed").values
    zos = ymean(run, "zos").values; zsq = ymean(run, "zossq").values
    eta_var = zsq - zos ** 2  # within-year (monthly-mean) SSH variance proxy
    ok = np.isfinite(s) & (area > 0)
    w = area * ok
    spd[name] = s
    summ[name] = {
        "En_end": en[-1], "En_yr2_mean": float(en[yr >= 1].mean()), "CFL_max": float(cfl.max()),
        "speed_yr2_areamean": float(np.nansum(s * w) / w.sum()),
        "speed_yr2_p99": float(np.nanpercentile(s[ok], 99)),
        "ssh_var_areamean_cm2": float(np.nansum(np.where(ok, eta_var, 0) * w) / w.sum() * 1e4),
    }

ref = spd["SADOURNY75_ENERGY"]
for name in RUNS:
    d = spd[name] - ref
    ok = np.isfinite(d) & (area > 0)
    summ[name]["speed_diff_rms_vs_energy"] = float(np.sqrt(np.nansum(d[ok] ** 2 * area[ok]) / area[ok].sum()))

json.dump(ke, open(OUT / "ke.json", "w"))
json.dump(summ, open(OUT / "summary.json", "w"), indent=1)

fig, ax = plt.subplots(2, 2, figsize=(13, 7), constrained_layout=True)
m = ax[0, 0].pcolormesh(lon, lat, ref, vmin=0, vmax=0.5, cmap="viridis", shading="auto")
ax[0, 0].set_title("ENERGY: year-2 mean surface speed (m/s)"); fig.colorbar(m, ax=ax[0, 0])
for a, name in zip([ax[0, 1], ax[1, 0]], ["SADOURNY75_ENSTRO", "ARAKAWA_HSU90"]):
    m = a.pcolormesh(lon, lat, spd[name] - ref, vmin=-0.1, vmax=0.1, cmap="RdBu_r", shading="auto")
    a.set_title(f"{name} minus ENERGY (m/s)"); fig.colorbar(m, ax=a)
for name in RUNS:
    ax[1, 1].plot(ke[name]["yr"], np.array(ke[name]["En"]) * 1e3, label=name)
ax[1, 1].set_xlabel("years"); ax[1, 1].set_ylabel("global mean KE (1e-3 m2/s2)"); ax[1, 1].legend()
for a in ax.flat[:3]:
    a.set_xlabel("nominal longitude (tripolar grid index, not true longitude north of 65N)"); a.set_ylabel("nominal latitude")
fig.savefig(OUT / "maps.png", dpi=110)
print(json.dumps(summ, indent=1))


# ---- 17 Nov: where the KE difference sits in depth (year-2, monthly 3D KE on z levels, month-length weighted)
BANDS = [(0, 200), (200, 1000), (1000, 3000), (3000, 7000)]
depth = {}
for name, run in RUNS.items():
    d = ARC / run / "output001"
    k = xr.open_dataset(d / "access-om3.mom6.3d.KE+z.1mon.mean.1901.nc", decode_timedelta=False)
    t = xr.open_dataset(d / "access-om3.mom6.3d.thkcello+z.1mon.mean.1901.nc", decode_timedelta=False)
    kv = [v for v in k.data_vars if v.startswith("KE")][0]
    K = k[kv].weighted(k["average_DT"]).mean("time"); H = t["thkcello"].weighted(t["average_DT"]).mean("time")
    z = [c for c in K.dims if c.startswith("z")][0]
    e = (K.fillna(0) * (H * static["areacello"]).fillna(0))  # m2/s2 * m3
    depth[name] = [float(e.where((K[z] >= lo) & (K[z] < hi), 0).sum()) for lo, hi in BANDS]
json.dump({"bands_m": BANDS, "ke_volint": depth, "note": "sum of KE x cell volume, m5 s-2; year 2 (1901)"},
          open(OUT / "depth.json", "w"), indent=1)
print({n: [f"{100*(a/b-1):+.0f}%" for a, b in zip(depth[n], depth["SADOURNY75_ENSTRO"])] for n in RUNS})
