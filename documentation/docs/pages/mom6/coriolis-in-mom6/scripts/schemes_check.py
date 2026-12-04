import numpy as np, json
from fractions import Fraction as Fr
from fsrc import run, RANGES
from swm import coriolis, E_,W_,N_,S_
M="/g/data/tm70/cyb561/repos/claude/decodingmom6-coriolis/src/MOM6"; rng=np.random.default_rng(3); n=12
q,uh,vh=(rng.standard_normal((n,n)) for _ in range(3)); out={}
def enstro(q,uh,vh,CAu,CAv):
    dz=(E_(CAv)-CAv)-(N_(CAu)-CAu); dh=-((uh-W_(uh))+(vh-S_(vh))); dhq=0.25*(dh+E_(dh)+N_(dh)+N_(E_(dh)))
    return float((q*dz-0.5*q*q*dhq).sum()/abs(q*dz).sum())
for s in RANGES:
    CAu,CAv=run(M,s,q,uh,vh); r={}
    r["energy"]=float((uh*CAu+vh*CAv).sum()/(abs(uh*CAu).sum()+abs(vh*CAv).sum()))
    r["enstrophy"]=enstro(q,uh,vh,CAu,CAv)
    # non-divergent transports from a streamfunction at corners: uh = -d(psi)/dy, vh = d(psi)/dx
    psi=rng.standard_normal((n,n)); und=-(psi-S_(psi)); vnd=(psi-W_(psi))
    a,b=run(M,s,q,und,vnd); r["enstrophy_nondivergent"]=enstro(q,und,vnd,a,b)
    a,b=run(M,s,np.full((n,n),1.3),uh,vh); r["uniform_q_matches_ENERGY"]=float(abs(a-run(M,"SADOURNY75_ENERGY",np.full((n,n),1.3),uh,vh)[0]).max())
    if s.startswith("SAD"):
        pa,pb=coriolis(q,uh,vh,s); r["hand_copy_vs_source"]=float(max(abs(pa-CAu).max(),abs(pb-CAv).max()))
    out[s]=r
# stencil weights of CAu(0,0): probe with unit impulses
W={}
c=5
for s in RANGES:
    w={}
    for dqi in range(-2,3):
        for dqj in range(-2,3):
            for kind in ("vh","uh"):
                for dfi in range(-2,3):
                    for dfj in range(-2,3):
                        Q=np.zeros((n,n)); U=np.zeros((n,n)); V=np.zeros((n,n)); Q[c+dqi,c+dqj]=1
                        (V if kind=="vh" else U)[c+dfi,c+dfj]=1
                        x=run(M,s,Q,U,V)[0][c,c]
                        if abs(x)>1e-14: w[f"{kind}({dfi},{dfj})*q({dqi},{dqj})"]=str(Fr(x).limit_denominator(48))
    W[s]=w
json.dump({"checks":out,"weights":W},open(__import__("paths").DATA / "schemes.json","w"),indent=1)
for s in out: print(s, {k:f"{v:.1e}" for k,v in out[s].items()})
for s in W:
    print(s); 
    for k,v in W[s].items(): print("   ",k,v)
