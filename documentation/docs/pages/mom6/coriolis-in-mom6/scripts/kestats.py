"""Kinetic energy from MOM6's ocean.stats.nc, whole depth and by depth band (used by the §6 compare scripts).

ocean.stats.nc holds, every model day, `KE` (total kinetic energy of each layer, J) and `En` ("Total Energy", J), which
is KE plus the available potential energy `APE`. The page's whole-depth numbers are kinetic energy, so they use
sum(KE over layers), not En. Depth bands use the layer's nominal z* depth (`Layer`, m).
"""
import glob
import numpy as np
import netCDF4 as nc

BANDS = [(0, 200), (200, 1000), (1000, 3000), (3000, 1e9)]
BAND_NAMES = ["0–200 m", "200 m–1 km", "1–3 km", "below 3 km"]


def daily(files):
    """{model day: KE per layer (J)} from ocean.stats.nc files, and the layers' nominal depths (m)."""
    out, z = {}, None
    for f in sorted(files):
        with nc.Dataset(f) as d:
            t = np.asarray(d["Time"][:], float)
            ke = np.asarray(d["KE"][:], float)
            z = np.asarray(d["Layer"][:], float)
        for k, row in zip(t, ke):
            out[float(k)] = row
    return out, z


def by_year(files, day0, year0=1900, full=365):
    """Annual means: {year: (total KE, [KE in each of BANDS])}. A stamp at the end of day k belongs to the year containing
    day k (day0 = 1 Jan of year0 in the model's no-leap day count); only years with `full` stamps are kept."""
    d, z = daily(files)
    k = np.array(sorted(d)); ke = np.array([d[x] for x in k])
    yr = (np.floor((k - day0 - 1e-6) / 365) + year0).astype(int)
    out = {}
    for y in sorted(set(yr)):
        m = yr == y
        if m.sum() < full:
            continue
        mean = ke[m].mean(0)
        out[int(y)] = (float(mean.sum()), [float(mean[(z >= lo) & (z < hi)].sum()) for lo, hi in BANDS])
    return out


def first_days(files, n=366):
    """Whole-depth KE at each of the first n daily stamps (day 0 = the branch state)."""
    d, _ = daily(files)
    return [float(d[k].sum()) for k in sorted(d)[:n]]


def stats_files(run_dir):
    return sorted(glob.glob(str(run_dir / "output*/ocean.stats.nc")))
