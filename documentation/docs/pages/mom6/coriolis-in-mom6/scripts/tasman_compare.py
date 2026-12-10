"""§6 Tasman Sea: SADOURNY75_ENERGY against SADOURNY75_ENSTRO and two noise members, at 1/4°, 1/10° and 1/20°.

Runs: the Tasman RYF branches (experiment-generator/README-tasman.md in mom6-coriolis-configs), found through
paths.TASMAN_ARCHIVE as tasman_ryf_<res>-{enstro,energy,noise1,noise2}. All four start from the end of the 10-year
spin-up (1 Jan 1910); noise1/2 add N(0, 1e-6 degC) to the restart's temperature (seeds 1, 2). Where they exist
(1/4° only) two more schemes are read from the same restart: lamb81 (ARAKAWA_LAMB81) and weno5 (WENOVI5TH_PV_ENSTRO).

Reads per member: ocean.stats.nc (kinetic energy of each layer, KE, every model day; not En, which adds the available
potential energy) and the daily surface
fields ssh, ssu, ssv (streamed month by month, so 1/20° fits in a few GB). Writes ../data/tasman/<res>.json with
  years                 complete model years present in all members
  KE                    per member, per year: whole-domain kinetic energy, all depths (J, sum of ocean.stats.nc KE)
  KE_band               per member, per year, per depth band (kestats.BANDS): kinetic energy (J)
  eke, mke              per member, per year: area mean of surface EKE (daily deviations from that year's mean) and
                        surface MKE (from that year's mean flow), m2 s-2
  KE_day                (only when lamb81/weno5 exist) per member, whole-domain KE at each of the first 365 days
  rms_ssh               area-weighted RMS difference of daily SSH (cm) between member pairs, every 5th day
  maps                  area-weighted RMS difference of time-mean SSH (cm, area mean removed) and of surface EKE
                        maps (m2 s-2) between pairs, over all years and over the last two
and, with --quicklook DIR, maps of mean EKE and SSH differences as PNG (not used by the page).

Usage: HDF5_USE_FILE_LOCKING=FALSE python tasman_compare.py [4th 10th 20th] [--quicklook DIR] [--stats-only]
--stats-only refreshes only KE, KE_band and KE_day in an existing <res>.json (seconds, no surface fields read).
"""
import argparse, glob, json, re, sys
from pathlib import Path
import numpy as np
import netCDF4 as nc
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
import kestats

BASE = ["enstro", "energy", "noise1", "noise2"]
EXTRA = ["lamb81", "weno5"]          # other schemes, read only if archived (1/4°)
BASE_PAIRS = [("energy", "enstro"), ("noise1", "enstro"), ("noise2", "enstro"), ("noise1", "noise2"),
              ("energy", "noise1"), ("energy", "noise2")]
DAY0 = 693135            # 1900-01-01 in the model's day count (NO_LEAP)
OUT = paths.DATA / "tasman"


def files(expt, kind):
    """{YYYY-MM: path} for one daily surface diagnostic, over all archived outputs."""
    d = {}
    for f in sorted(glob.glob(str(paths.TASMAN_ARCHIVE / expt / f"output*/access-om3.mom6.2d.{kind}.1day.mean.*.nc"))):
        d[re.search(r"(\d{4}-\d{2})\.nc$", f).group(1)] = f
    return d


def ke_stats(expt, years, first_year=False):
    """Whole-domain KE and KE by depth band per year (J), and optionally the first 365 days (kestats)."""
    f = kestats.stats_files(paths.TASMAN_ARCHIVE / expt)
    by = kestats.by_year(f, DAY0)
    out = dict(KE=[by[int(y)][0] for y in years], KE_band=[by[int(y)][1] for y in years])
    if first_year:
        out["KE_day"] = kestats.first_days(f)
    return out


def stats_only(res):
    """Refresh the ocean.stats-derived entries of an existing <res>.json."""
    J = json.loads((OUT / f"{res}.json").read_text())
    J.setdefault("members", [m for m in BASE + EXTRA if m in J["eke"]])
    extra = any(m in EXTRA for m in J["members"])
    for k in ("En", "En_day"):
        J.pop(k, None)
    J["KE"], J["KE_band"] = {}, {"bands": kestats.BAND_NAMES}
    if extra:
        J["KE_day"] = {}
    for m in J["members"]:
        st = ke_stats(f"tasman_ryf_{res}-{m}", J["years"], extra)
        J["KE"][m] = st["KE"]; J["KE_band"][m] = st["KE_band"]
        if extra:
            J["KE_day"][m] = st["KE_day"]
    (OUT / f"{res}.json").write_text(json.dumps(J, indent=1))
    print("refreshed KE in", OUT / f"{res}.json")


def read(f, v):
    with nc.Dataset(f) as d:
        return np.ma.filled(d[v][:].astype("f8"), 0.0)


def analyse(res, quicklook=None):
    MEM = BASE + [m for m in EXTRA if (paths.TASMAN_ARCHIVE / f"tasman_ryf_{res}-{m}").is_dir()]
    PAIRS = BASE_PAIRS + [(m, "enstro") for m in MEM if m in EXTRA]
    ex = {m: f"tasman_ryf_{res}-{m}" for m in MEM}
    months = sorted(set.intersection(*[set(files(ex[m], "ssh")) for m in MEM]))
    years = [y for y in sorted({m[:4] for m in months}) if sum(m[:4] == y for m in months) == 12]
    months = [m for m in months if m[:4] in years]
    print(res, f"{len(years)} complete years in all {len(MEM)} members: {years[0]}-{years[-1]}", flush=True)
    with nc.Dataset(glob.glob(str(paths.TASMAN_ARCHIVE / ex["enstro"] / "output000/access-om3.mom6.static.nc"))[0]) as s:
        area = np.ma.filled(s["areacello"][:].astype("f8"), 0) * (np.ma.filled(s["wet"][:], 0) > 0)
        lon = np.nanmean(s["geolon"][:].filled(np.nan), 0); lat = np.nanmean(s["geolat"][:].filled(np.nan), 1)
    W = area / area.sum(); wet = area > 0
    acc = {(m, y): {} for m in MEM for y in years}
    rms = {f"{p}-{q}": [] for p, q in PAIRS}; days = []
    for mo in months:
        F = {}
        for m in MEM:
            ssh = read(files(ex[m], "ssh")[mo], "ssh")
            uv = files(ex[m], "SSU_SSV")[mo]
            u = read(uv, "ssu"); v = read(uv, "ssv")
            u = 0.5 * (u[..., :-1] + u[..., 1:]); v = 0.5 * (v[:, :-1] + v[:, 1:])   # symmetric memory -> h points
            for x in (ssh, u, v):
                x[:, ~wet] = 0
            F[m] = (ssh, u, v)
            d = acc[(m, mo[:4])]
            for name, x in (("ssh", ssh), ("u", u), ("v", v)):
                d[name] = d.get(name, 0) + x.sum(0); d[name + "2"] = d.get(name + "2", 0) + (x * x).sum(0)
            d["n"] = d.get("n", 0) + ssh.shape[0]
        with nc.Dataset(files(ex["enstro"], "ssh")[mo]) as d:
            days += list(np.asarray(d["time"][:], "f8"))
        for p, q in PAIRS:
            rms[f"{p}-{q}"] += list(np.sqrt((((F[p][0] - F[q][0]) ** 2) * W).sum((1, 2))))
        print(" ", mo, flush=True)

    def wmean(x): return float((x * W).sum())
    def wrms(x, demean=False):
        if demean: x = x - wmean(x)
        return float(np.sqrt((x * x * W).sum()))

    ann = {}                     # (member, year) -> mean ssh, eke, mke maps
    for (m, y), d in acc.items():
        n = d["n"]; mu, mv = d["u"] / n, d["v"] / n
        ann[(m, y)] = dict(ssh=d["ssh"] / n, eke=0.5 * (d["u2"] / n - mu ** 2 + d["v2"] / n - mv ** 2),
                           mke=0.5 * (mu ** 2 + mv ** 2))
    extra = any(m in EXTRA for m in MEM)
    st = {m: ke_stats(ex[m], years, extra) for m in MEM}
    out = {"res": res, "members": MEM, "years": [int(y) for y in years], "KE": {}, "KE_band": {"bands": kestats.BAND_NAMES},
           "eke": {}, "mke": {}, "maps": {},
           "rms_ssh": {"day": [round(x - days[0], 1) for x in days[::5]],
                       **{k: [round(100 * x, 4) for x in v[::5]] for k, v in rms.items()}}}
    if extra:                                        # how fast the other schemes' gap opens (first year, daily)
        out["KE_day"] = {m: st[m]["KE_day"] for m in MEM}
    for m in MEM:
        out["KE"][m] = st[m]["KE"]; out["KE_band"][m] = st[m]["KE_band"]
        for k in ("eke", "mke"):
            out[k][m] = [wmean(ann[(m, y)][k]) for y in years]
    for wn, wy in [("all", years), ("last2", years[-2:])]:
        mean = {m: {k: np.mean([ann[(m, y)][k] for y in wy], 0) for k in ("ssh", "eke")} for m in MEM}
        out["maps"][wn] = {"years": [int(y) for y in wy],
                           "ssh_cm": {f"{p}-{q}": 100 * wrms(mean[p]["ssh"] - mean[q]["ssh"], True) for p, q in PAIRS},
                           "eke": {f"{p}-{q}": wrms(mean[p]["eke"] - mean[q]["eke"]) for p, q in PAIRS}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{res}.json").write_text(json.dumps(out, indent=1))
    print("wrote", OUT / f"{res}.json")

    if quicklook:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        mean = {m: {k: np.mean([ann[(m, y)][k] for y in years], 0) for k in ("ssh", "eke")} for m in MEM}
        mk = lambda x: np.ma.masked_where(~wet, x)
        oth = MEM[1:]
        fig, axs = plt.subplots(2, len(oth) + 1, figsize=(3.75 * (len(oth) + 1), 6.4), constrained_layout=True)
        axs[0][0].pcolormesh(lon, lat, mk(np.log10(np.maximum(mean["enstro"]["eke"], 1e-5))), vmin=-4, vmax=-.5)
        axs[0][0].set_title("enstro log10 surface EKE")
        axs[1][0].pcolormesh(lon, lat, mk(mean["enstro"]["ssh"] - wmean(mean["enstro"]["ssh"])), cmap="RdBu_r", vmin=-.8, vmax=.8)
        axs[1][0].set_title("enstro mean SSH (m)")
        le = np.percentile(np.abs(mean["energy"]["eke"] - mean["enstro"]["eke"])[wet], 99)
        for k, m in enumerate(oth):
            axs[0][k + 1].pcolormesh(lon, lat, mk(mean[m]["eke"] - mean["enstro"]["eke"]), cmap="RdBu_r", vmin=-le, vmax=le)
            axs[0][k + 1].set_title(f"EKE {m} - enstro")
            x = mean[m]["ssh"] - mean["enstro"]["ssh"]
            axs[1][k + 1].pcolormesh(lon, lat, mk(100 * (x - wmean(x))), cmap="RdBu_r", vmin=-4, vmax=4)
            axs[1][k + 1].set_title(f"SSH {m} - enstro (cm)")
        for ax in axs.flat:
            ax.set_aspect(1 / np.cos(np.deg2rad(36))); ax.set_facecolor("#cfcfcf")
        fig.suptitle(f"Tasman {res}: means over {years[0]}-{years[-1]}")
        Path(quicklook).mkdir(parents=True, exist_ok=True)
        fig.savefig(Path(quicklook) / f"tasman_maps_{res}.png", dpi=90); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("res", nargs="*", default=["4th", "10th", "20th"])
    ap.add_argument("--quicklook")
    ap.add_argument("--stats-only", action="store_true")
    a = ap.parse_args()
    for r in a.res:
        stats_only(r) if a.stats_only else analyse(r, a.quicklook)
