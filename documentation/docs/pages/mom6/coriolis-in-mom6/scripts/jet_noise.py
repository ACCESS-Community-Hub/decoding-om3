"""§5 yardstick for chance: how far apart do two jet runs drift when they differ by one part in a million?

Versions A and B, ENSTRO (the §5 runs) against nudged copies made by hand from the jet{A,B}-enstro inputs and run with the
same executable on 4 cores (run to day 1, then restarted to day 400; jet_perturb_u.py makes the nudged restarts; see ../reproduce.md):
  <V>-c0      run to day 1, then restarted unchanged to day 400 (checks that a restart reproduces ENSTRO)
  <V>-r1, -r2 the same restart with u multiplied by 1 + 1e-6 r, r uniform in [-1, 1] (seeds 1, 2)
  <V>-n1, -n2 (optional) the initial kick VELOCITY_IC_PERTURB_AMP scaled by 1 +- 1e-6 from day 0; this only rescales one
              pattern, so it is a weaker nudge
Prints the §5 table's three numbers (energy change, enstrophy change, speckle; as in real.table, measured from ENSTRO's
start for the restarted runs) for every scheme and copy, the spread of the copies, and the largest energy drift.

Usage: python jet_noise.py NOISE_RUNS [--json ../data/jet_noise.json]
"""
import json, sys
from pathlib import Path
import numpy as np
import real

SCHEMES = dict(zip(real.TAG, real.SCH))
COPIES = ["c0", "r1", "r2", "n1", "n2"]


def speckle(rel):
    rv = real.nc(rel)["RV"][-1, 0, :, 1:].filled(0.0).astype(float); sm = rv.copy()
    sm[1:-1] = (rv[:-2] + rv[1:-1] + rv[2:]) / 3; sm = (np.roll(sm, 1, 1) + sm + np.roll(sm, -1, 1)) / 3
    return float(((rv - sm) ** 2).mean() / (rv ** 2).mean())


def stats(rel, ref=None):
    """End-of-run energy change (%), enstrophy change (%) and speckle, as in real.table; a restarted run is measured
    from the start of ref (energy from day 0, enstrophy from the first snapshot, with ref's mean q)."""
    ref = ref or rel
    e0 = real.energy(ref)[1][0]; z0, c = real.enstrophy(ref, with_c=True)
    return [float(100 * (real.energy(rel)[1][-1] / e0 - 1)), float(100 * (real.enstrophy(rel, c=c)[-1] / z0[0] - 1)), speckle(rel)]


def drift(rel, ref):
    """Largest |En / En_ref - 1| over the times both runs saved."""
    t, e = real.energy(rel); t0, e0 = real.energy(ref)
    i = np.searchsorted(np.asarray(t0), np.asarray(t)); ok = (i < len(t0)) & (np.asarray(t0)[np.minimum(i, len(t0) - 1)] == t)
    return float(np.abs(np.asarray(e)[ok] / np.asarray(e0)[i[ok]] - 1).max())


def main():
    noise = Path(sys.argv[1]); where = real.where
    real.where = lambda rel: noise / rel.split("/")[1] if rel.split("/")[1][:2] in ("A-", "B-") else where(rel)
    out = {}
    for v in "AB":
        ref = f"jet{v}/enstro"
        cop = [n for n in COPIES if (noise / f"{v}-{n}" / "ocean.stats.nc").exists()]
        runs = {t: stats(f"jet{v}/{t}") for t in real.TAG}
        runs |= {n: stats(f"jet{v}/{v}-{n}", None if n.startswith("n") else ref) for n in cop}
        dr = {n: drift(f"jet{v}/{v}-{n}", ref) for n in cop}
        grp = lambda ks: [[min(runs[k][i] for k in ks), max(runs[k][i] for k in ks)] for i in range(3)]
        rk = ["enstro"] + [n for n in cop if n.startswith("r")]
        out[v] = {"runs": runs, "max_energy_drift_vs_enstro": dr, "random_copies_range": grp(rk),
                  "schemes_range_no_robust": grp([k for k in real.TAG if k not in ("alblend", "robust")])}
        print(f"== version {v}")
        for k, r in runs.items():
            lab = SCHEMES.get(k) or f"ENSTRO copy {k}"
            print(f"  {lab:20s} {r[0]:+7.2f} % / {r[1]:+6.1f} % / {r[2]:.3f}" + (f"   max drift {dr[k]:.1e}" if k in dr else ""))
        for name, key in (("ENSTRO + random copies", "random_copies_range"), ("schemes (no ROBUST)", "schemes_range_no_robust")):
            print(f"  {name:24s}", " | ".join(f"{a:+.2f}..{b:+.2f}" for a, b in out[v][key]))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
