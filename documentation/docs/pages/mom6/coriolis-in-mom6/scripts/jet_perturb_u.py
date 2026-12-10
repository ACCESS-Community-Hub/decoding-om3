"""§5 jet nudged copies (jet_noise.py). Nudge a MOM6 restart: u -> u * (1 + 1e-6 * r), r uniform in [-1, 1] (seeded), every other field unchanged.
The jet channel wraps east-west and the restart (symmetric memory) stores the wrapped u column twice, first and last;
the first is set equal to the last after the nudge, and the 'checksum' attribute is rewritten as MOM6 computes it
(64-bit wrapping sum of the float64 bit patterns, each point once, i.e. without the first column), or MOM6 stops with
"Checksum of input field u ... does not match".
Usage: python jet_perturb_u.py IN_RES OUT_RES SEED   (OUT_RES is a copy of IN_RES, changed in place)"""
import shutil, sys
import numpy as np, netCDF4 as nc


def checksum(a):
    with np.errstate(over="ignore"):
        return "%16X" % int(np.asarray(a, dtype="<f8")[..., 1:].view(np.uint64).sum(dtype=np.uint64))


src, dst, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
shutil.copyfile(src, dst)
with nc.Dataset(dst, "r+") as d:
    v = d["u"]; v.set_auto_maskandscale(False); u = np.asarray(v[:], dtype="<f8")
    assert np.array_equal(u[..., 0], u[..., -1]) and checksum(u) == v.getncattr("checksum").strip()
    new = u * (1 + 1e-6 * np.random.default_rng(seed).uniform(-1, 1, u.shape)); new[..., 0] = new[..., -1]
    v[:] = new; v.setncattr("checksum", checksum(new))
    print(dst, "max |du|", float(np.abs(new - u).max()), "max |u|", float(np.abs(u).max()), "checksum", checksum(new))
