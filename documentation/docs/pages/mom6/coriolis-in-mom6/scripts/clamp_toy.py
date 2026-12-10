"""The tiny ocean with the safety clamp on: CAu - gKEu (in units of f v = 1e-5 m s-2) at all 64 u-points, for each
scheme, without the clamp (the toy runs found through paths.toy) and with it (copies of those runs with one line,
BOUND_CORIOLIS = True, added to MOM_override; nothing else differs).

Usage: python clamp_toy.py CLAMP_RUNS_DIR [--json out.json]
CLAMP_RUNS_DIR holds one folder per CORIOLIS_SCHEME value, each with its toy.nc.
"""
import json, pathlib, sys
import check_toy as ct
import paths


def main():
    clamp = pathlib.Path(sys.argv[1])
    out = {}
    for s in paths.TOY:
        a, b = ct.load(paths.toy(s)), ct.load(clamp / s)
        off, on = (a["CAu"] - a["gKEu"]) / 1e-5, (b["CAu"] - b["gKEu"]) / 1e-5
        out[s] = {"off_min": float(off.min()), "off_max": float(off.max()),
                  "on_min": float(on.min()), "on_max": float(on.max())}
        print(f"{s:22s} no clamp {off.min():.4f} to {off.max():.4f}   clamp {on.min():.6f} to {on.max():.6f}")
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
