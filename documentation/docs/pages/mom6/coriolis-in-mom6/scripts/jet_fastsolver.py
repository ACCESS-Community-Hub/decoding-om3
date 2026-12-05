"""§5 fast-solver test, made fair: does the fast solver's own Coriolis setting (SADOURNY), or the clamp, matter once the
fast solver's q = f / (total depth) varies from cell to cell?

Three sets of the jet, version A with SPLIT = True (DT = 600 s, 400 days), each with four runs: ENERGY, ENSTRO,
ENSTRO with SADOURNY = False, and ENSTRO + BOUND_CORIOLIS (as OM3):
  flat  : the §5 runs (constant f, flat floor; found through real.where, e.g. coriolis_jet-jetS-*)
  beta  : copies of those with BETA = 1.6E-11 m-1 s-1, BETA_LAT_REF = 320 km in MOM_input
  ridge : copies with TOPO_CONFIG = "Phillips", PHILLIPS_HTOP = 375 m (a ridge with a gap and a seamount)
For each run: total energy En (ocean.stats.nc) relative to ENSTRO's in the same set, largest |difference| over the run,
and the largest cell-to-cell change of the fast solver's q (f / depth) from ocean_geometry.nc.

Usage: python jet_fastsolver.py BETA_RUNS RIDGE_RUNS [--json ../data/jet_fastsolver.json]
(each RUNS folder has one subfolder per run: energy, enstro, enstro-sadourny-flip, om3like)
"""
import json, sys
from pathlib import Path
import numpy as np
import netCDF4 as nc
import real

RUNS = ["energy", "enstro", "enstro-sadourny-flip", "om3like"]


def en(d):
    with nc.Dataset(d / "ocean.stats.nc") as f:
        return np.asarray(f["En"][:], float)


def q_step(d):
    """Largest relative change of f / D between neighbouring ocean cells (both directions)."""
    with nc.Dataset(d / "ocean_geometry.nc") as g:
        D = np.asarray(g["D"][:], float); f = np.asarray(g["f"][:], float)
    fh = 0.25 * (f[:-1, :-1] + f[1:, :-1] + f[:-1, 1:] + f[1:, 1:]) if f.shape != D.shape else f
    q = fh / D
    return float(max(np.abs(np.diff(q, axis=0) / q[:-1]).max(), np.abs(np.diff(q, axis=1) / q[:, :-1]).max()))


def main():
    sets = {"flat": {r: real.where(f"jetS/{r}") for r in RUNS},
            "beta": {r: Path(sys.argv[1]) / r for r in RUNS}, "ridge": {r: Path(sys.argv[2]) / r for r in RUNS}}
    out = {}
    for k, S in sets.items():
        e0 = en(S["enstro"]); out[k] = {"q_step": q_step(S["enstro"])}
        for r in RUNS:
            e = en(S[r]); n = min(len(e), len(e0))
            out[k][r] = {"energy_change_pct": float(100 * (e[n - 1] / e[0] - 1)),
                         "max_rel_diff_vs_enstro": float(np.abs(e[:n] / e0[:n] - 1).max())}
        print(f"{k:6s} q step {out[k]['q_step']:.1e}  " + "  ".join(
            f"{r}: {out[k][r]['energy_change_pct']:+.3f} % ({out[k][r]['max_rel_diff_vs_enstro']:.0e})" for r in RUNS))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
