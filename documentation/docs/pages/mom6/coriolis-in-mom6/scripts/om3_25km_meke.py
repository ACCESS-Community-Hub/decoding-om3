"""Global 25 km: does the eddy parameterisation respond to the Coriolis scheme?

MEKE_KU is the viscosity MOM6's MEKE adds, 0.6 * sqrt(2 MEKE) * mixing length (MOM_MEKE.F90 line 915 at d11a149). With
these settings (MEKE_KHCOEFF = 1, MEKE_KHTH_FAC = 0.3, KHTH = 0) the GM thickness diffusivity is 0.3 * sqrt(2 MEKE) *
the same length (with a further factor of at most 1, and Kh/Ku <= 1/0.6), so GM is at most half of MEKE_KU. Yearly area means of the monthly MEKE_KU for ENSTRO,
ENERGY and the two nudged copies, 1920-1924: whole ocean, Southern Ocean (40-65S) and the Tasman box (145-180E, 48-25S).

Usage (from scripts/, CORIOLIS_25KM_ARCHIVE set as for om3_25km_compare.py): python om3_25km_meke.py [--json ../data/om3_25km_meke.json]
"""
import json, sys
import numpy as np
import netCDF4 as nc
import om3_25km_compare as oc
import paths


def main():
    with nc.Dataset(paths.OM3_25KM_CONTROL / "output020/access-om3.mom6.static.nc") as s:
        area = np.ma.filled(s["areacello"][:].astype("f8"), 0) * (np.ma.filled(s["wet"][:], 0) > 0)
        lat, lon = np.asarray(s["geolat"][:]), np.asarray(s["geolon"][:]) % 360
    regions = {"global": np.ones_like(area, bool), "southern_ocean": (lat > -65) & (lat < -40),
               "tasman": (lon >= 145) & (lon <= 180) & (lat >= -48) & (lat <= -25)}
    out = {r: {} for r in regions}
    out["tasman_p90"] = []          # area-weighted 90th percentile of each yearly-mean map in the Tasman box (m2/s)
    for m in oc.MEM:
        for r in regions:
            out[r][m] = []
        for y in range(oc.YEAR0, oc.YEAR0 + 5):
            with nc.Dataset(oc.f(m, y, "MEKE_KU.1mon.mean")) as d:
                k = np.ma.filled(d["MEKE_KU"][:].astype("f8"), np.nan).mean(0)
            for r, sel in regions.items():
                ok = np.isfinite(k) & (area > 0) & sel
                out[r][m].append(float((k * area)[ok].sum() / area[ok].sum()))
            ok = np.isfinite(k) & (area > 0) & regions["tasman"]
            v, w = k[ok], area[ok]; o = np.argsort(v); cw = np.cumsum(w[o]) / w.sum()
            out["tasman_p90"].append(float(v[o][np.searchsorted(cw, 0.9)]))
    for r in regions:
        e = np.array(out[r]["enstro"])
        for m in oc.MEM:
            pc = 100 * (np.array(out[r][m]) / e - 1)
            print(f"{r:15s} {m:7s} " + " ".join(f"{v:7.1f}" for v in out[r][m]) + "  m2/s;  vs ENSTRO % "
                  + " ".join(f"{p:+5.1f}" for p in pc))
    print(f"Tasman box, 90th percentile of MEKE_KU: {min(out['tasman_p90']):.2f} to {max(out['tasman_p90']):.2f} m2/s")
    if "--json" in sys.argv:
        open(sys.argv[sys.argv.index("--json") + 1], "w").write(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
