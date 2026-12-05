"""§5 jet version C: the lower layer thins to nothing over a ridge. What does each scheme do where it is thin?

The runs (made by hand, see ../reproduce.md) are the jet A inputs (64 x 64 cells of 10 km, DT = 40 s, SPLIT = False) with
TOPO_CONFIG = "Phillips", PHILLIPS_HTOP = 600 m: the ridge's crest is 400 m deep, above the interface between the two layers
(about 500 m), so there the lower layer is 1e-10 m thick (MOM6's smallest thickness). One folder per run, found through
real.where('jetC/<run>') (CORIOLIS_JET_C): the six schemes, plus
  om3like       ENSTRO + clamp + fast solver, DT = 600 s (the jetS om3like inputs over the same ridge)
  enstro-split  ENSTRO + fast solver, DT = 600 s, no clamp
  enstro-clamp  ENSTRO + clamp, DT = 40 s, no fast solver
For each run: the §5 table's numbers (energy change, upper-layer enstrophy change, speckle; real.table), how many cells have
a lower layer under 1 m at the end, the largest rise in total energy over any 10 days (nothing forces the jet, so any rise is
made by the numerics), and the fastest lower-layer flow across faces (east-west or north-south) where the lower layer is under 5 m thick on
one side or both (daily snapshots: the largest, and on how many days it is over 1 m/s), against the fastest flow in the
upper layer.

With --om3-ic, also the share of ACCESS-OM3 cells that are that thin in a starting state (MOM_IC.nc of the 1/4° Tasman Sea
run, tasman_ryf_4th/output000): its z* coordinate keeps all 75 levels in every column, and those below the sea floor are
MIN_THICKNESS = 1 mm thick.

Usage: python jet_c.py [--om3-ic <TASMAN_ARCHIVE>/tasman_ryf_4th/output000/MOM_IC.nc] [--json ../data/jet_c.json]
"""
import json, sys
from pathlib import Path
import numpy as np
import real

RUNS = real.TAG + ["om3like", "enstro-split", "enstro-clamp", "energy-split"]
THIN = 5.0  # m


def numbers(rel):
    e = float(real.pct(real.energy(rel)[1])[-1]); z = float(real.pct(real.enstrophy(rel))[-1])
    rv = real.nc(rel)["RV"][-1, 0, :, 1:].filled(0.0).astype(float); sm = rv.copy()
    sm[1:-1] = (rv[:-2] + rv[1:-1] + rv[2:]) / 3; sm = (np.roll(sm, 1, 1) + sm + np.roll(sm, -1, 1)) / 3
    d = real.nc(rel); h = d["h"][:].filled(0.0)
    u = np.abs(d["u"][:, :, :, 1:].filled(0.0))      # u faces; the first column repeats the last (x wraps)
    v = np.abs(d["v"][:, :, 1:-1, :].filled(0.0))    # interior v faces (the walls carry no flow)
    assert v.shape[2] == h.shape[2] - 1, "symmetric grid expected"
    hu = np.minimum(h, np.roll(h, -1, axis=3)); hv = np.minimum(h[:, :, :-1], h[:, :, 1:])  # thinner side of each face
    thin = np.maximum(np.where(hu[:, 1] < THIN, u[:, 1], 0.0).max(axis=(1, 2)), np.where(hv[:, 1] < THIN, v[:, 1], 0.0).max(axis=(1, 2)))
    up = max(float(u[:, 0].max()), float(v[:, 0].max()))
    t, en = (np.asarray(a, float) for a in real.energy(rel)); w = int(round(10 / (t[1] - t[0])))
    return {"energy_pct": e, "max_10day_energy_rise_pct": float(100 * ((en[w:] - en[:-w]) / en[0]).max()), "enstrophy_upper_pct": z, "speckle": float(((rv - sm) ** 2).mean() / (rv ** 2).mean()),
            "cells_lower_under_1m_end": int((h[-1, 1] < 1.0).sum()), "cells": int(h[-1, 1].size),
            "max_speed_upper": up, "max_speed_thin_lower": float(thin.max()),
            "days_thin_lower_over_1ms": int((thin > 1.0).sum()), "days": int(len(thin))}


def om3_thin(path):
    """Share of ocean cells (in columns deeper than 1 m) no thicker than 1.01 mm, and of columns with at least one."""
    import netCDF4
    with netCDF4.Dataset(path) as d:
        h = np.squeeze(d["h"][:].filled(np.nan))
    ocean = np.nansum(h, axis=0) > 1.0; thin = (h <= 1.01e-3) & ocean[None]
    return {"cells": float(thin.sum() / (ocean.sum() * h.shape[0])), "columns": float(thin.any(axis=0).sum() / ocean.sum())}


def main():
    out = {r: numbers(f"jetC/{r}") for r in RUNS if real.ok(f"jetC/{r}")}
    if "--om3-ic" in sys.argv:
        out["om3_tasman_4th_ic_share_1mm"] = om3_thin(sys.argv[sys.argv.index("--om3-ic") + 1])
        print("ACCESS-OM3 1/4° Tasman starting state, layers 1 mm thick:", out["om3_tasman_4th_ic_share_1mm"])
    for r, n in ((r, n) for r, n in out.items() if r in RUNS):
        print(f"{r:13s} {n['energy_pct']:+7.2f} % / {n['enstrophy_upper_pct']:+6.1f} % / {n['speckle']:.2f}   "
              f"lower < 1 m in {n['cells_lower_under_1m_end']} of {n['cells']} cells; fastest flow: upper layer "
              f"{n['max_speed_upper']:.2f} m/s, lower layer where < {THIN:.0f} m {n['max_speed_thin_lower']:.2f} m/s "
              f"(over 1 m/s on {n['days_thin_lower_over_1ms']} of {n['days']} days); largest 10-day energy rise "
              f"{n['max_10day_energy_rise_pct']:+.2f} %")
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
