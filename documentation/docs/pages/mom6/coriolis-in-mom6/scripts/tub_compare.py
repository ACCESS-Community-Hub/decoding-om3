"""Compare the ANU-TUB branches (ENSTRO control, ENERGY, ENSTRO + 1e-6 degC noise) from ocean.stats.nc.

Usage: HDF5_USE_FILE_LOCKING=FALSE python tub_compare.py   (runs found through paths.py)
Prints, per model year: mean whole-domain kinetic energy (J, sum of the layers' KE; not En, which adds the
available potential energy) per branch and % difference from the ENSTRO control,
then KE by depth band (z* layer target depths) for the latest complete year present in all three.
Writes ../data/tub_compare.json. Only reads small ocean.stats.nc files, so it is quick.
"""
import json
from pathlib import Path
import numpy as np
import netCDF4
import paths

ARCH = paths.ARCHIVE
RUNS = {"ENSTRO": "tub-enstro", "ENERGY": "tub-energy", "ENSTRO+noise": "tub-enstro-pert"}
BANDS = [(0, 200), (200, 1000), (1000, 3000), (3000, 1e9)]


def load(exp):
    out = {}
    for d in sorted((ARCH / exp).glob("output*")):
        f = d / "ocean.stats.nc"
        if not f.exists():
            continue
        with netCDF4.Dataset(f) as s:
            t = np.asarray(s["Time"][:])          # days since model start
            ke = np.asarray(s["KE"][:])           # (time, layer), J
            en = ke.sum(1)                        # whole-domain KE, J (ocean.stats En would add APE)
            z = np.asarray(s["Layer"][:])         # z* target depth, m
        out[d.name] = dict(year=int(t[-1] // 365), en=en[1:].mean(), ke=ke[1:].mean(0), z=z)
    return out


data = {k: load(v) for k, v in RUNS.items()}
common = sorted(set.intersection(*(set(d) for d in data.values())))
res = {"years": [], "bands": {}}
print(f"{'output':10}{'model yr':>9}" + "".join(f"{k:>16}" for k in RUNS) + "   (mean KE, J; % vs ENSTRO)")
for o in common:
    c = data["ENSTRO"][o]["en"]
    row = {k: data[k][o]["en"] for k in RUNS}
    pct = {k: 100 * (v / c - 1) for k, v in row.items()}
    res["years"].append(dict(output=o, model_year=data["ENSTRO"][o]["year"], mean_En=row, pct_vs_enstro=pct))
    print(f"{o:10}{data['ENSTRO'][o]['year']:>9}" + "".join(f"{row[k]:11.4e} ({pct[k]:+4.1f}%)" for k in RUNS))
if common:
    o = common[-1]
    z = data["ENSTRO"][o]["z"]
    print(f"\nKE by depth band, {o} (% vs ENSTRO):")
    for lo, hi in BANDS:
        m = (z >= lo) & (z < hi)
        c = data["ENSTRO"][o]["ke"][m].sum()
        p = {k: 100 * (data[k][o]["ke"][m].sum() / c - 1) for k in RUNS}
        lab = f"{lo:.0f}-{hi:.0f} m" if hi < 1e8 else f">{lo:.0f} m"
        res["bands"][lab] = p
        print(f"  {lab:12}" + "".join(f"{k:>14} {p[k]:+6.1f}%" for k in RUNS if k != "ENSTRO"))
print("\nRead ENERGY against ENSTRO+noise: a scheme effect smaller than the noise member's drift is not distinguishable from chance.")
(paths.DATA / "tub_compare.json").write_text(json.dumps(res, indent=1, default=float))
