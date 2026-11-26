"""Check 2b for the Phase 1 toy: redo CorAdCalc's Coriolis term by hand from the
model's own diagnostics (PV, vh, uh at the same RK stage) and compare with the
model's CAu - gKEu (the Coriolis + relative-vorticity part of CAu).

Formulas written from MOM_CoriolisAdv.F90 at MOM6 d11a149:
  q definition       lines 525-532
  ENERGY / ENSTRO    lines 709-720
  AH90 a,b,c,d       lines 564-574 ; AL81 a,b,c,d,ep_u lines 576-584
  a,b,c,d use        lines 721-727 ; AL81 extra term lines 867-871
Index convention: Fortran (I,J) corner = NE corner of cell (i,j); arrays here are
[j-1, i-1] (0-based), doubly periodic, so S(A,dj,di) is A at (j+dj, i+di).
Usage: python check_toy.py [--json out.json]   (toy runs found through paths.py)
"""
import json, pathlib, sys
import numpy as np
import netCDF4

DX = 1.0e4  # m, from LENLON = 80 km / NIGLOBAL = 8
POINT = (4, 4)  # (I, j) of the worked u-point, 1-based

def S(A, dj, di):
    return np.roll(A, (-dj, -di), axis=(0, 1))

def hand(scheme, q, vh, uh):
    qN, qS = q, S(q, -1, 0)                                  # q(I,J), q(I,J-1)
    vW, vE, vWs, vEs = vh, S(vh, 0, 1), S(vh, -1, 0), S(vh, -1, 1)  # vh(i,J) vh(i+1,J) vh(i,J-1) vh(i+1,J-1)
    if scheme == "SADOURNY75_ENERGY":
        return 0.25 * (qN * (vE + vW) + qS * (vWs + vEs)) / DX
    if scheme == "SADOURNY75_ENSTRO":
        return 0.125 * (qN + qS) * ((vE + vW) + (vWs + vEs)) / DX
    qW, qE, qSW, qSE = S(q, 0, -1), S(q, 0, 1), S(q, -1, -1), S(q, -1, 1)
    if scheme == "ARAKAWA_HSU90":
        a = (qN + qE + qS) / 12; b = (qN + qW + qS) / 12
        c = (qN + qSW + qS) / 12; d = (qN + qSE + qS) / 12
        return (a * vE + c * vWs + b * vW + d * vEs) / DX
    if scheme == "ARAKAWA_LAMB81":
        b = ((qN + qSW) + 2 * (qW + qS)) / 24
        c = (2 * (qN + qSW) + (qW + qS)) / 24
        a = (2 * (qE + qS) + (qN + qSE)) / 24        # a(I-1,j) line shifted by one in I
        d = ((qE + qS) + 2 * (qN + qSE)) / 24
        ep = ((qN - qSW) + (qW - qS)) / 24           # ep_u(i,j), i = I
        extra = (ep * S(uh, 0, -1) - S(ep, 0, 1) * S(uh, 0, 1)) / DX
        return (a * vE + c * vWs + b * vW + d * vEs) / DX + extra
    if scheme == "ARAKAWA_LAMB_BLEND":
        # MOM_CoriolisAdv.F90 lines 585-618 at d11a149, defaults CORIOLIS_BLEND_F_EFF_MAX = 4, CORIOLIS_BLEND_WT_LIN = 0.125.
        # Weights are computed per cell from the four corner values of Ih_q = 1/h_q = q / (f + zeta).
        Fe_m2 = F_EFF_MAX - 2.0; rat_lin = 1.5 * Fe_m2 / max(WT_LIN, 1e-16)
        Ih = q / (F0 + RVg[0])                                   # Ih_q at every corner
        corners = [Ih, S(Ih, 0, -1), S(Ih, -1, 0), S(Ih, -1, -1)]  # q(I,J), q(I-1,J), q(I,J-1), q(I-1,J-1) of cell i=I
        mn, mx = np.minimum.reduce(corners), np.maximum.reduce(corners)
        rat = np.where(mx < 1e15 * mn, mx / mn - 1.0, 1e15)
        AL = np.where(rat <= Fe_m2, 1.0, np.where(rat < 1.5 * Fe_m2, 3.0 * Fe_m2 / rat - 2.0, 0.0))
        Sad = np.where(rat <= 1.5 * Fe_m2, 0.0, np.where(rat <= rat_lin, 1.0 - 1.5 * Fe_m2 / rat,
              np.where(rat < 2.0 * rat_lin, 1.0 - (WT_LIN / rat_lin) * (rat - 2.0 * rat_lin), 1.0)))
        qNE, qNW, qSE_, qSW_ = qN, qW, qS, qSW                   # corners of cell i=I: q(I,J), q(I-1,J), q(I,J-1), q(I-1,J-1)
        b = Sad * 0.25 * qNE + (1 - Sad) * (((2 - AL) * qNE + AL * qSW_) + 2 * (qNW + qSE_)) / 24
        c = Sad * 0.25 * qSE_ + (1 - Sad) * (((2 - AL) * qSE_ + AL * qNW) + 2 * (qNE + qSW_)) / 24
        AL1, Sad1 = S(AL, 0, 1), S(Sad, 0, 1)                    # a(I,j), d(I,j) come from the loop at I+1
        a = Sad1 * 0.25 * qN + (1 - Sad1) * (((2 - AL1) * qN + AL1 * qSE) + 2 * (qE + qS)) / 24
        d = Sad1 * 0.25 * qS + (1 - Sad1) * (((2 - AL1) * qS + AL1 * qE) + 2 * (qN + qSE)) / 24
        ep = AL * ((qN - qSW) + (qW - qS)) / 24                  # ep_u(i,j), i = I
        extra = (ep * S(uh, 0, -1) - S(ep, 0, 1) * S(uh, 0, 1)) / DX
        return (a * vE + c * vWs + b * vW + d * vEs) / DX + extra
    return None

F0, F_EFF_MAX, WT_LIN = 1.0e-4, 4.0, 0.125
RVg = [0.0]   # relative vorticity at corners; set from the run by main() before hand() is called

def load(run):
    with netCDF4.Dataset(run / "toy.nc") as d:
        def g(n):  # last record, layer 1; drop the symmetric-memory index 0 (periodic copy)
            a = np.array(d[n][-1, 0], dtype=float)
            if a.shape[0] == 9: a = a[1:]
            if a.shape[1] == 9: a = a[:, 1:]
            return a
        return {n: g(n) for n in ("PV", "vh", "uh", "CAu", "gKEu", "RV", "h", "v")}

def main():
    out = {}
    import paths
    I, j = POINT
    for s, run in ((s, paths.toy(s)) for s in paths.TOY):  # toy runs found through paths.py
        if not (run / "toy.nc").exists(): continue
        x = load(run)
        cor = x["CAu"] - x["gKEu"]
        RVg[0] = x["RV"]
        h_ = hand(s, x["PV"], x["vh"], x["uh"])
        r = {"model_Cor_at_point_1e-5": cor[j-1, I-1] / 1e-5,
             "gKEu_at_point": x["gKEu"][j-1, I-1],
             "q_N": x["PV"][j-1, I-1], "q_S": x["PV"][j-2, I-1],
             "vh": {"i,J": x["vh"][j-1, I-1], "i+1,J": x["vh"][j-1, I],
                    "i,J-1": x["vh"][j-2, I-1], "i+1,J-1": x["vh"][j-2, I]},
             "max_abs_uh": float(np.abs(x["uh"]).max()), "max_abs_RV": float(np.abs(x["RV"]).max())}
        if h_ is not None:
            err = np.abs(h_ - cor) / np.abs(cor).max()
            r["hand_at_point_1e-5"] = h_[j-1, I-1] / 1e-5
            r["max_rel_err_all_u_points"] = float(err.max())
            r["pass"] = bool(err.max() < 1e-12)
        out[s] = r
        print(f'{s:20s} model {r["model_Cor_at_point_1e-5"]:.12f}'
              + (f'  hand {r["hand_at_point_1e-5"]:.12f}  max err/max|model| {r["max_rel_err_all_u_points"]:.1e}  '
                 + ("PASS" if r["pass"] else "FAIL") if h_ is not None else "  (no hand formula yet)"))
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
