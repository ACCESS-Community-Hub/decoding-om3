"""Check 2b for the Phase 1 toy: redo CorAdCalc's Coriolis term by hand from the
model's own diagnostics (PV, vh, uh at the same RK stage) and compare with the
model's CAu - gKEu (the Coriolis + relative-vorticity part of CAu).

Formulas written from MOM_CoriolisAdv.F90 at MOM6 d11a149:
  q definition       lines 525-532
  ENERGY / ENSTRO    lines 709-720
  AH90 a,b,c,d       lines 564-574 ; AL81 a,b,c,d,ep_u lines 576-584
  a,b,c,d use        lines 721-727 ; AL81 extra term lines 867-871
  ROBUST_ENSTRO      lines 729-751 (PV_ADV_SCHEME = PV_ADV_CENTERED, the default)
  WENO 3rd/5th/7th   lines 757-865 (CAu), reconstructions lines 1453-1880 (fac_fn, *_h_weight_reconstruction)
ROBUST_ENSTRO is the one scheme that also reads h and v directly. MOM6 calls it in the last stage of the step with
h_av = (h + hp)/2 and the stage velocity vpp (MOM_dynamics_unsplit.F90 lines 459-480), which the toy does not write
out; the check uses the mean of the start state (h_ic.nc, INITIAL_V_CONST) and the end state instead, so for that
scheme it can only agree to the size of that approximation (pass level 1e-8 instead of 1e-12, reported as such).
The toy wraps round in both directions, so every point takes the full-order WENO path (no land in any stencil).
WENO's weights come from smoothness indicators of f + zeta, which in the toy differ only at round-off level, so
the formulas below copy MOM6's arithmetic in the same order: they are a transcription, not a re-derivation.
Index convention: Fortran (I,J) corner = NE corner of cell (i,j); arrays here are
[j-1, i-1] (0-based), doubly periodic, so S(A,dj,di) is A at (j+dj, i+di).
Also, per scheme, the net work of the Coriolis term over the whole toy (what Lean's keTendency adds up):
  W = sum_u uh*(CAu - gKEu) + sum_v vh*(CAv - gKEv), reported as W / (sum of |each term|), so 0 means no net work
  and the size is relative to the work done point by point. The grid is uniform, so dx*dy is a common factor.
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
    if scheme == "ROBUST_ENSTRO":
        h, v = FIELDS["h"], FIELDS["v"]
        def heff(vh_, v_, ha, hb):                           # lines 734-736: |vh/dx| / |v|, kept between ha and hb
            He = np.abs(vh_ / DX) / (EPS_VEL + np.abs(v_))
            He = np.maximum(He, np.minimum(ha, hb))
            return np.minimum(He, np.maximum(ha, hb))
        H1 = heff(vW, v, h, S(h, 1, 0))                      # vh(i,J),     h(i,j)   h(i,j+1)
        H2 = heff(vWs, S(v, -1, 0), S(h, -1, 0), h)          # vh(i,J-1),   h(i,j-1) h(i,j)
        H3 = heff(vE, S(v, 0, 1), S(h, 0, 1), S(h, 1, 1))    # vh(i+1,J),   h(i+1,j) h(i+1,j+1)
        H4 = heff(vEs, S(v, -1, 1), S(h, -1, 1), S(h, 0, 1)) # vh(i+1,J-1), h(i+1,j-1) h(i+1,j)
        av = F0 + RVg[0]
        return 0.5 * (av + S(av, -1, 0)) * ((vW + vEs) + (vWs + vE)) / (H_TINY + ((H1 + H4) + (H2 + H3))) / DX
    if scheme.startswith("WENOVI"):
        av = F0 + RVg[0]                                     # abs_vort at corners
        hq = av / q                                          # h_q at corners: q = abs_vort / h_q (line 532)
        v_u = 0.25 / DX * ((vE + vW) + (vWs + vEs))          # same transport average as ENSTRO
        n = {"WENOVI3RD_PV_ENSTRO": 2, "WENOVI5TH_PV_ENSTRO": 3, "WENOVI7TH_PV_ENSTRO": 4}[scheme]
        col = lambda A: [S(A, m, 0) for m in range(-n, n)]   # A(I, J-n .. J+n-1)
        return weno(n, col(av), col(hq), v_u) * v_u
    return None

def fac(tau, b):                                             # fac_fn, line 1458
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.abs(b) > 1.0e-20 * tau, (1 + tau / b) ** 2, 1.0e40)

def weno(n, q, h, u):
    """MOM6's weno_{three,five,seven}_h_weight_reconstruction: reconstruct f+zeta and h_q at the u-point from the
    upwind side (sign of u), divide. q, h: lists of 2n corner arrays from J-n to J+n-1. Returns q_u."""
    up = [np.where(u > 0, a, b) for a, b in zip(q, q[::-1])], [np.where(u > 0, a, b) for a, b in zip(h, h[::-1])]
    Q, H = up                                                # Q[k] = q(k+1) of the Fortran for u > 0, mirrored for u <= 0
    if n == 2:                                               # lines 1465-1557
        R0 = lambda x: (x[0] + x[1]) * 0.5
        R1 = lambda x: (-x[0] + 3 * x[1]) * 0.5
        B = lambda x: (x[0] - x[1]) ** 2
        c = [R0(Q[1:3]), R1(Q[0:2])]; d = [R0(H[1:3]), R1(H[0:2])]; b = [B(Q[1:3]), B(Q[0:2])]
        tau = np.abs(b[0] - b[1]); lin = [2.0 / 3.0, 1.0 / 3.0]
        w = [lin[0] * fac(tau, b[0]), lin[1] * fac(tau, b[1])]; s_ = 1. / (w[0] + w[1])
        w = [w[0] * s_, w[1] * s_]
        vr = (w[0] * c[0]) + (w[1] * c[1]); hr = (w[0] * d[0]) + (w[1] * d[1])
        mid = (H[2], H[1])
    elif n == 3:                                             # lines 1562-1700
        R = [lambda x: ((2 * x[0] + 5 * x[1]) - x[2]) / 6.0 * 1.0, lambda x: ((-x[0] + 5 * x[1]) + 2 * x[2]) * (1.0 / 6.0),
             lambda x: ((2 * x[0] - 7 * x[1]) + 11 * x[2]) * (1.0 / 6.0)]
        R[0] = lambda x: ((2 * x[0] + 5 * x[1]) - x[2]) * (1.0 / 6.0)
        Bf = [lambda x: (x[0] * ((10 * x[0] - 31 * x[1]) + 11 * x[2])) + ((x[1] * (25 * x[1] - 19 * x[2])) + 4 * (x[2] * x[2])),
              lambda x: (x[0] * ((4 * x[0] - 13 * x[1]) + 5 * x[2])) + ((x[1] * (13 * x[1] - 13 * x[2])) + 4 * (x[2] * x[2])),
              lambda x: (x[0] * ((4 * x[0] - 19 * x[1]) + 11 * x[2])) + ((x[1] * (25 * x[1] - 31 * x[2])) + 10 * (x[2] * x[2]))]
        sl = [slice(2, 5), slice(1, 4), slice(0, 3)]
        c = [R[k](Q[sl[k]]) for k in range(3)]; d = [R[k](H[sl[k]]) for k in range(3)]; b = [Bf[k](Q[sl[k]]) for k in range(3)]
        tau = np.abs(b[0] - b[2])
        w = [(3.0 / 10.0) * fac(tau, b[0]), (3.0 / 5.0) * fac(tau, b[1]), (1.0 / 10.0) * fac(tau, b[2])]
        s_ = 1. / ((w[0] + w[1]) + w[2]); w = [x * s_ for x in w]
        vr = ((w[0] * c[0]) + (w[1] * c[1])) + (w[2] * c[2]); hr = ((w[0] * d[0]) + (w[1] * d[1])) + (w[2] * d[2])
        mid = (H[2], H[3])
    else:                                                    # lines 1705-1880
        C = 1.0 / 24.0
        R = [lambda x: (((6 * x[0] + 26 * x[1]) - 10 * x[2]) + 2 * x[3]) * C,
             lambda x: (14 * (x[1] + x[2]) - 2 * (x[0] + x[3])) * C,
             lambda x: (((2 * x[0] - 10 * x[1]) + 26 * x[2]) + 6 * x[3]) * C,
             lambda x: (((-6 * x[0] + 26 * x[1]) - 46 * x[2]) + 50 * x[3]) * C]
        Bf = [lambda x: ((x[0] * ((2.107 * x[0] - 9.402 * x[1]) + (7.042 * x[2] - 1.854 * x[3]))) + (x[1] * ((11.003 * x[1] - 17.246 * x[2]) + 4.642 * x[3]))) + ((x[2] * (7.043 * x[2] - 3.882 * x[3])) + 0.547 * (x[3] * x[3])),
              lambda x: ((x[0] * ((0.547 * x[0] - 2.522 * x[1]) + (1.922 * x[2] - 0.494 * x[3]))) + (x[1] * ((3.443 * x[1] - 5.966 * x[2]) + 1.602 * x[3]))) + ((x[2] * (2.843 * x[2] - 1.642 * x[3])) + 0.267 * (x[3] * x[3])),
              lambda x: ((x[0] * ((0.267 * x[0] - 1.642 * x[1]) + (1.602 * x[2] - 0.494 * x[3]))) + (x[1] * ((2.843 * x[1] - 5.966 * x[2]) + 1.922 * x[3]))) + ((x[2] * (3.443 * x[2] - 2.522 * x[3])) + 0.547 * (x[3] * x[3])),
              lambda x: ((x[0] * ((0.547 * x[0] - 3.882 * x[1]) + (4.642 * x[2] - 1.854 * x[3]))) + (x[1] * ((7.043 * x[1] - 17.246 * x[2]) + 7.042 * x[3]))) + ((x[2] * (11.003 * x[2] - 9.402 * x[3])) + 2.107 * (x[3] * x[3]))]
        sl = [slice(3, 7), slice(2, 6), slice(1, 5), slice(0, 4)]
        c = [R[k](Q[sl[k]]) for k in range(4)]; d = [R[k](H[sl[k]]) for k in range(4)]; b = [Bf[k](Q[sl[k]]) for k in range(4)]
        tau = np.abs((b[0] - b[3]) + 3 * (b[1] - b[2]))
        lin = [4.0 / 35.0, 18.0 / 35.0, 12.0 / 35.0, 1.0 / 35.0]
        w = [lin[k] * fac(tau, b[k]) for k in range(4)]
        s_ = 1. / ((w[0] + w[1]) + (w[2] + w[3])); w = [x * s_ for x in w]
        vr = ((w[0] * c[0]) + (w[1] * c[1])) + ((w[2] * c[2]) + (w[3] * c[3]))
        hr = ((w[0] * d[0]) + (w[1] * d[1])) + ((w[2] * d[2]) + (w[3] * d[3]))
        mid = (H[3], H[4])
    hr = np.minimum(np.maximum(mid[0], mid[1]), hr); hr = np.maximum(np.minimum(mid[0], mid[1]), hr)  # limiter
    return vr / np.maximum(hr, H_SUBROUNDOFF)

F0, F_EFF_MAX, WT_LIN = 1.0e-4, 4.0, 0.125
EPS_VEL, H_TINY, H_SUBROUNDOFF = 1.0e-10, 1.0e-10, 1.0e-30  # eps_vel (line 274); ANGSTROM default; tiny, never active here
RVg = [0.0]   # relative vorticity at corners; set from the run by main() before hand() is called
FIELDS = {}   # h and v of the run, for ROBUST_ENSTRO

def load(run):
    with netCDF4.Dataset(run / "toy.nc") as d:
        def g(n):  # last record, layer 1; drop the symmetric-memory index 0 (periodic copy)
            a = np.array(d[n][-1, 0], dtype=float)
            if a.shape[0] == 9: a = a[1:]
            if a.shape[1] == 9: a = a[:, 1:]
            return a
        return {n: g(n) for n in ("PV", "vh", "uh", "CAu", "gKEu", "CAv", "gKEv", "RV", "h", "v")}

def start_state(run):
    """h and v at the start of the step: the h_ic.nc the run used, and the uniform INITIAL_V_CONST of its parameters."""
    import paths, re
    with netCDF4.Dataset(paths.TOY_INPUT / "h_ic.nc") as d:
        name = [k for k in d.variables if d[k].ndim >= 2][0]
        h0 = np.array(d[name][:], dtype=float).squeeze()
    doc = (run / "MOM_parameter_doc.all").read_text()
    v0 = float(re.search(r"^INITIAL_V_CONST\s*=\s*([-0-9.eE+]+)", doc, re.M).group(1))
    return h0, v0

def prepare(s, run, x):
    """Set the extra fields hand() needs for scheme s; return (pass level, note)."""
    RVg[0] = x["RV"]; FIELDS.clear(); FIELDS.update(x)
    if s == "ROBUST_ENSTRO":                                 # mid-step h, v estimated as mean of start and end
        h0, v0 = start_state(run)
        FIELDS.update(h=0.5 * (h0 + x["h"]), v=0.5 * (v0 + x["v"]))
        return 1e-8, "  (h, v: mean of start and end of step)"
    return 1e-12, ""

def main():
    out = {}
    import paths
    I, j = POINT
    for s, run in ((s, paths.toy(s)) for s in paths.TOY):  # toy runs found through paths.py
        if not (run / "toy.nc").exists(): continue
        x = load(run)
        cor = x["CAu"] - x["gKEu"]
        tol, note = prepare(s, run, x)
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
            r["pass"] = bool(err.max() < tol); r["pass_level"] = tol
        wu, wv = x["uh"] * cor, x["vh"] * (x["CAv"] - x["gKEv"])   # transport x Coriolis acceleration, u- and v-points
        r["net_work_rel"] = float((wu.sum() + wv.sum()) / (np.abs(wu).sum() + np.abs(wv).sum()))
        out[s] = r
        print(f'{s:20s} model {r["model_Cor_at_point_1e-5"]:.12f}'
              + (f'  hand {r["hand_at_point_1e-5"]:.12f}  max err/max|model| {r["max_rel_err_all_u_points"]:.1e}  '
                 + ("PASS" if r["pass"] else "FAIL") + note if h_ is not None else "  (no hand formula yet)"))
    print("Net work of the Coriolis term over the toy, sum(uh*Cor_u + vh*Cor_v) / sum|terms| (0 = no net work):")
    for s, r in out.items():
        print(f'{s:20s} {r["net_work_rel"]:+.1e}')
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
