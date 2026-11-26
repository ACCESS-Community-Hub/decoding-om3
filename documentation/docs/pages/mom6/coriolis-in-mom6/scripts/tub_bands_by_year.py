"""Per-year KE by depth band (% vs ENSTRO) for the ANU-TUB branches. Run like tub_compare.py; writes ../data/tub025.json."""
import runpy, io, contextlib, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(Path(__file__).resolve().parent / "tub_compare.py"))
data, common, BANDS, RUNS = g["data"], g["common"], g["BANDS"], g["RUNS"]
for lo, hi in BANDS:
    lab = f"{lo:.0f}-{hi:.0f} m" if hi < 1e8 else f">{lo:.0f} m"
    out = []
    for o in common:
        z = data["ENSTRO"][o]["z"]; m = (z >= lo) & (z < hi)
        c = data["ENSTRO"][o]["ke"][m].sum()
        out.append(" ".join(f"{k[:6]} {100*(data[k][o]['ke'][m].sum()/c-1):+5.1f}%" for k in RUNS if k != "ENSTRO"))
    print(f"{lab:12} | " + " | ".join(f"yr{data['ENSTRO'][o]['year']}: {s}" for o, s in zip(common, out)))

# Save for the page (page/tub025.py): per model year, % vs ENSTRO, total and by band.
import json
res = {"bands": [], "years": [], "total": {}, "band_pct": {}}
for lo, hi in BANDS:
    res["bands"].append(f"{lo:.0f}-{hi:.0f} m" if hi < 1e8 else f">{lo:.0f} m")
for o in common:
    res["years"].append(data["ENSTRO"][o]["year"])
for k in RUNS:
    if k == "ENSTRO":
        continue
    res["total"][k] = [100 * (data[k][o]["en"] / data["ENSTRO"][o]["en"] - 1) for o in common]
    res["band_pct"][k] = []
    for lo, hi in BANDS:
        row = []
        for o in common:
            z = data["ENSTRO"][o]["z"]; m = (z >= lo) & (z < hi)
            row.append(100 * (data[k][o]["ke"][m].sum() / data["ENSTRO"][o]["ke"][m].sum() - 1))
        res["band_pct"][k].append(row)
out = Path(__file__).resolve().parent.parent / "data" / "tub025.json"
out.write_text(json.dumps(res, indent=1, default=float))
print("wrote", out)
