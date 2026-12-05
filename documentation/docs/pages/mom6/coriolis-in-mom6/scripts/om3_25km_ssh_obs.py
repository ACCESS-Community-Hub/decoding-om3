"""§6 global 25 km against altimetry: which scheme's sea-level variability is closer to the observed? (Claude Code, 2026-12-03)

Follows ACCESS-Community-Hub/access-om3-paper-1 notebooks/SSH.ipynb (time-mean and standard deviation of SSH, model vs
CMEMS), with the model standard deviation taken from the online mean of zos**2 (zossq):
    std = sqrt(mean(zossq) - mean(zos)**2)   over 1920-1924 (5 RYF years)
so it contains all sub-monthly variability, like the daily observations. The old notebook used the std of the monthly
means of zos; that is kept here as std_monthly, to show the size of the difference.
Observations: CMEMS SEALEVEL_GLO_PHY_L4_MY_008_047 daily absolute dynamic topography (adt), 0.125 deg, the last five
complete years (2019-2023; RYF model years are not real years, so the window only matches in length). Also the std of
the observations' monthly means, for the like-for-like check of the old method.
Everything is averaged onto a 1 x 1 degree grid; comparisons use 60S-60N where both have data.

Steps:
  obs   stream the daily files once (sum, sum of squares, monthly means) -> CACHE/obs_1deg.npz   (~10 GB read)
  model per member -> CACHE/model_<m>_1deg.npz
  stats -> ../data/om3_25km_ssh_obs.json (numbers in the 25 km text, figure 23), ../data/om3_25km_ssh_obs_map.json
         (the map in figure 23, on 2-degree cells), and with --figure DIR a PNG remake of the notebook figure.
Usage: HDF5_USE_FILE_LOCKING=FALSE python om3_25km_ssh_obs.py {obs,model,stats} CACHE [--figure DIR]
"""
import argparse, glob, json, sys, warnings
from pathlib import Path
import numpy as np
import netCDF4 as nc
sys.path.insert(0, str(Path(__file__).resolve().parent))
from om3_25km_compare import MEM, YEAR0, outdir
from om3_25km_regional import REGIONS

CMEMS = Path("/g/data/av17/access-nri/OM3/CMEMS/SEALEVEL_GLO_PHY_L4_MY_008_047/"
             "cmems_obs-sl_glo_phy-ssh_my_allsat-l4-duacs-0.125deg_P1D_202411")
OBS_YEARS = list(range(2019, 2024))
YEARS = list(range(YEAR0, YEAR0 + 5))
LAT1 = np.arange(-89.5, 90, 1.0); LON1 = np.arange(0.5, 360, 1.0)      # 1-degree cell centres, lon 0-360


def obs(cache):
    s = s2 = 0.0; n = 0; months = []
    for y in OBS_YEARS:
        for mo in range(1, 13):
            fs = sorted(glob.glob(str(CMEMS / f"{y}" / f"{mo:02d}" / "*.nc")))
            ms = 0.0
            for f in fs:
                with nc.Dataset(f) as d:
                    d.set_auto_mask(True)
                    a = d["adt"][0].astype("f8")            # (lat 1440, lon 2880), lon -180..180
                    lon = d["longitude"][:]
                a = np.ma.filled(a, np.nan)
                s = s + a; s2 = s2 + a * a; n += 1; ms = ms + a
            months.append(ms / len(fs))
            print(y, mo, len(fs), flush=True)
    mean = s / n; std = np.sqrt(np.maximum(s2 / n - mean ** 2, 0))
    std_m = np.std(np.array(months), 0)
    # to lon 0-360, then 1-degree block means (8 x 8 cells); any NaN in a block -> NaN
    order = np.argsort(np.asarray(lon) % 360)
    blk = lambda x: x[:, order].reshape(180, 8, 360, 8).mean((1, 3))
    np.savez_compressed(Path(cache) / "obs_1deg.npz", mean=blk(mean), std=blk(std), std_monthly=blk(std_m),
                        ndays=n, years=OBS_YEARS)


def model_grid():
    with nc.Dataset(outdir("energy", YEAR0) / "access-om3.mom6.static.nc") as s:
        lon = np.ma.filled(s["geolon"][:].astype("f8"), np.nan) % 360
        lat = np.ma.filled(s["geolat"][:].astype("f8"), np.nan)
        A = np.ma.filled(s["areacello"][:].astype("f8"), 0) * (np.ma.filled(s["wet"][:], 0) > 0)
    j = np.clip(np.floor(lat + 90).astype(int), 0, 179); i = np.clip(np.floor(lon).astype(int), 0, 359)
    return j * 360 + i, A


def to1deg(x, idx, A):
    ok = (A > 0) & np.isfinite(x)
    w = np.bincount(idx[ok], A[ok], 180 * 360)
    v = np.bincount(idx[ok], (x * A)[ok], 180 * 360)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = v / w
    out[w == 0] = np.nan
    return out.reshape(180, 360)


def model(cache):
    idx, A = model_grid()
    for m in MEM:
        zs = zq = 0.0; months = []
        for y in YEARS:
            with nc.Dataset(outdir(m, y) / f"access-om3.mom6.2d.zos.1mon.mean.{y}.nc") as d:
                z = np.ma.filled(d["zos"][:].astype("f8"), np.nan)
            with nc.Dataset(outdir(m, y) / f"access-om3.mom6.2d.zossq.1mon.mean.{y}.nc") as d:
                q = np.ma.filled(d["zossq"][:].astype("f8"), np.nan)
            zs = zs + z.sum(0); zq = zq + q.sum(0); months.extend(list(z))
        nmo = len(months)
        mean = zs / nmo
        std = np.sqrt(np.maximum(zq / nmo - mean ** 2, 0))
        std_m = np.std(np.array(months), 0)
        np.savez_compressed(Path(cache) / f"model_{m}_1deg.npz", mean=to1deg(mean, idx, A), std=to1deg(std, idx, A),
                            std_monthly=to1deg(std_m, idx, A))
        print(m, flush=True)


def stats(cache, figure=None):
    O = dict(np.load(Path(cache) / "obs_1deg.npz"))
    M = {m: dict(np.load(Path(cache) / f"model_{m}_1deg.npz")) for m in MEM}
    LON, LAT = np.meshgrid(LON1, LAT1)
    w0 = np.cos(np.deg2rad(LAT))
    valid = np.isfinite(O["std"]) & np.all([np.isfinite(M[m]["std"]) for m in MEM], 0) & (np.abs(LAT) <= 60)
    obs_std = O["std"]
    thr = np.nanpercentile(obs_std[valid], 90)
    masks = {}
    for r, b in REGIONS.items():
        masks[r] = valid.copy() if b is None else valid & (LON >= b[0]) & (LON <= b[1]) & (LAT >= b[2]) & (LAT <= b[3])
    masks["eddy_rich_obs"] = valid & (obs_std >= thr)          # top 10 % of 1-degree cells by observed std
    out = {"obs_years": OBS_YEARS, "model_years": YEARS, "grid": "1x1 degree, 60S-60N where model and obs both valid",
           "regions": {}}
    for r, mk in masks.items():
        w = w0 * mk; w = w / w.sum()
        o = obs_std
        R = {"obs_mean_std_cm": float(100 * np.nansum(o * w)),
             "obs_mean_std_monthly_cm": float(100 * np.nansum(O["std_monthly"] * w))}
        for m in MEM:
            x = M[m]["std"]; xm = M[m]["std_monthly"]
            d = np.where(mk, x - o, 0)
            oc = o[mk] - np.sum(np.where(mk, o, 0) * w); xc = x[mk] - np.sum(np.where(mk, x, 0) * w)
            ww = w[mk]
            R[m] = {"mean_std_cm": float(100 * np.sum(np.where(mk, x, 0) * w)),
                    "mean_std_monthly_cm": float(100 * np.sum(np.where(mk, xm, 0) * w)),
                    "bias_cm": float(100 * np.sum(d * w)),
                    "rmse_cm": float(100 * np.sqrt(np.sum(d * d * w))),
                    "corr": float(np.sum(ww * oc * xc) / np.sqrt(np.sum(ww * oc ** 2) * np.sum(ww * xc ** 2)))}
        out["regions"][r] = R
    dst = Path(__file__).resolve().parent.parent / "data" / "om3_25km_ssh_obs.json"
    dst.write_text(json.dumps(out, indent=1)); print("wrote", dst)
    # the map on the page (figure 23): observed and ENSTRO std on 2-degree cells (means of the valid 1-degree cells)
    blk = lambda z: np.nanmean(np.where(valid, z, np.nan).reshape(90, 2, 180, 2), (1, 3))
    rows = slice(15, 75)                                                  # 60S-60N
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)                   # all-NaN cells (land) -> NaN
        mp = {"obs": blk(obs_std)[rows], "enstro": blk(M["enstro"]["std"])[rows]}
    cm = lambda z: [[None if not np.isfinite(v) else round(float(100 * v), 1) for v in r] for r in z]
    dm = dst.with_name("om3_25km_ssh_obs_map.json")
    dm.write_text(json.dumps({"deg": 2, "lat0": -60, "lon0": 0, "what": "sea-level std (cm), rows south to north",
                              "obs_std_cm": cm(mp["obs"]), "enstro_std_cm": cm(mp["enstro"])}, separators=(",", ":")))
    print("wrote", dm)
    if figure:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        import cartopy.crs as ccrs, cmocean as cm
        Path(figure).mkdir(parents=True, exist_ok=True)
        pr = ccrs.Robinson(central_longitude=-100); tr = ccrs.PlateCarree()
        fig, ax = plt.subplots(3, 3, figsize=(18, 11), subplot_kw={"projection": pr})
        def show(a, z, title, cmap, vmin, vmax):
            # start the grid at 80E, the seam of a Robinson map centred on 100W, so no cell straddles it
            lon_r = np.concatenate([LON1[80:], LON1[:80] + 360]); z = np.concatenate([z[:, 80:], z[:, :80]], 1)
            p = a.pcolormesh(lon_r, LAT1, np.ma.masked_invalid(z), transform=tr, cmap=cmap, vmin=vmin, vmax=vmax, shading="auto")
            a.coastlines(lw=.3); a.set_title(title, fontsize=10); return p
        glob_mean = lambda z: np.nansum(z * w0 * np.isfinite(z)) / np.nansum(w0 * np.isfinite(z))
        p1 = show(ax[0, 0], M["enstro"]["mean"] - glob_mean(M["enstro"]["mean"]), "mean SSH ENSTRO 1920-1924 (RYF)", cm.cm.balance, -1.65, 1.65)
        show(ax[0, 1], M["energy"]["mean"] - glob_mean(M["energy"]["mean"]), "mean SSH ENERGY 1920-1924 (RYF)", cm.cm.balance, -1.65, 1.65)
        show(ax[0, 2], O["mean"] - glob_mean(O["mean"]), f"mean SSH CMEMS {OBS_YEARS[0]}-{OBS_YEARS[-1]}", cm.cm.balance, -1.65, 1.65)
        p2 = show(ax[1, 0], M["enstro"]["std"], "SSH std ENSTRO (from zossq)", cm.cm.deep, 0, .3)
        show(ax[1, 1], M["energy"]["std"], "SSH std ENERGY (from zossq)", cm.cm.deep, 0, .3)
        show(ax[1, 2], O["std"], "SSH std CMEMS (daily)", cm.cm.deep, 0, .3)
        p3 = show(ax[2, 0], 100 * (M["enstro"]["std"] - O["std"]), "SSH std ENSTRO - obs (cm)", "RdBu_r", -8, 8)
        show(ax[2, 1], 100 * (M["energy"]["std"] - O["std"]), "SSH std ENERGY - obs (cm)", "RdBu_r", -8, 8)
        p4 = show(ax[2, 2], 100 * (M["energy"]["std"] - M["enstro"]["std"]), "SSH std ENERGY - ENSTRO (cm)", "RdBu_r", -3, 3)
        for p, a, lab in [(p1, ax[0, :], "mean SSH (m, global mean removed)"), (p2, ax[1, :], "SSH std (m)"),
                          (p3, ax[2, :2], "model - obs (cm)"), (p4, ax[2, 2], "ENERGY - ENSTRO (cm)")]:
            fig.colorbar(p, ax=a, shrink=.8, label=lab)
        fig.savefig(Path(figure) / "om3_25km_ssh_obs.png", dpi=90, bbox_inches="tight"); print("wrote figure")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=["obs", "model", "stats"])
    a.add_argument("cache")
    a.add_argument("--figure")
    o = a.parse_args()
    Path(o.cache).mkdir(parents=True, exist_ok=True)
    {"obs": lambda: obs(o.cache), "model": lambda: model(o.cache), "stats": lambda: stats(o.cache, o.figure)}[o.step]()
