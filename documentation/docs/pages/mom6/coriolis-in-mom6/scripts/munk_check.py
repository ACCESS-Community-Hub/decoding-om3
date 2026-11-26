"""Boundary-current width against Munk for the gyre runs: where the northward/southward flow first reverses,
in units of delta_M = (KH/beta)^(1/3), at the middle latitude (Munk: 2*pi/sqrt(3) = 3.63), and where it peaks
(Munk: 2*pi/(3*sqrt(3)) = 1.21). Reads KH, TAUX_MAGNITUDE and grid size from each run's MOM_parameter_doc.all.
Usage: python munk_check.py   (gyre runs found through paths.py)"""
import glob, re, sys, pathlib
import numpy as np, netCDF4

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import paths
L = paths.ARCHIVE; BETA = 2e-11


def par(d, k):
    m = re.search(rf"^{k}\s*=\s*([^!\s]+)", (d / "MOM_parameter_doc.all").read_text(), re.M)
    return float(m[1].replace("E", "e")) if m else None


def width(d, t=-1):
    nc = netCDF4.Dataset(d / "snap.nc"); v = nc["v"][t, 0].filled(0.0); x = nc["xh"][:] * 1e3
    p = v[v.shape[0] // 2]; p = p / p[np.argmax(np.abs(p))]
    dm = (par(d, "KH") / BETA) ** (1 / 3)
    k0 = int(np.argmax(p)); neg = np.nonzero(p[k0:] < 0)[0]  # first reversal after the peak; NaN if none
    k = k0 + int(neg[0]) if neg.size else None
    zc = np.interp(0, [-p[k - 1], -p[k]], [x[k - 1], x[k]]) / dm if k else np.nan
    return float(nc["time"][t]), dm, x[np.argmax(p)] / dm, zc, (x[1] - x[0]) / 1e3


rows = [("gyre (base, enstro)", sorted(L.glob("coriolis_gyre3-gyre-enstro-[0-9a-f]*/output000")))]
for b in ("nodrag-kh8400", "nodrag-kh67200"):
    rows.append((b, sorted(L.glob(f"coriolis_gyre_nodrag-{b}-[0-9a-f]*/output000"))))
for b in ("munk-long", "munk-weakwind", "munk-fine", "munk-bigvisc"):
    rows.append((b, sorted(L.glob(f"coriolis_gyre_munk-{b}-[0-9a-f]*/output000"))))
print(f"{'run':22s} {'day':>5s} {'dx km':>6s} {'dM km':>6s} {'peak/dM':>8s} {'reverse/dM':>10s}   Munk: 1.21, 3.63")
for name, hits in rows:
    if not hits: print(f"{name:22s} missing"); continue
    d = hits[0]
    for t in ((0, -1) if name == "munk-long" else (-1,)):
        day, dm, pk, zc, dx = width(d, t)
        print(f"{name:22s} {day:5.0f} {dx:6.1f} {dm/1e3:6.0f} {pk:8.2f} {zc:10.2f}")
