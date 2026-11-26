"""Run MOM6's Coriolis stencils straight from the Fortran source text.

No hand transcription: the assignment statements are read from the pinned
source file, mechanically rewritten as Python (Fortran is case-insensitive, so
I/i and J/j are the same index) and executed on a doubly periodic grid with
unit spacing.  Loop bounds, masks and the layer index k are dropped."""
import re, numpy as np, pathlib, sys
ARR = "q a b c d ep_u ep_v uh vh cau cav".split()
RANGES = {  # scheme -> (coefficient lines, CAu lines, CAv lines) in MOM_CoriolisAdv.F90
 "SADOURNY75_ENERGY": ([], [(711,713)], [(938,940)]),
 "SADOURNY75_ENSTRO": ([], [(718,719)], [(945,946)]),
 "ARAKAWA_HSU90":     ([(565,575)], [(726,727)], [(953,956)]),
 "ARAKAWA_LAMB81":    ([(577,584)], [(726,727),(869,870)], [(953,956),(1111,1112)]),
}
class Arr:
    def __init__(s,n): s.n=n; s.v=np.zeros((n,n))
    def __getitem__(s,ij): return s.v[ij[0]%s.n, ij[1]%s.n]
    def __setitem__(s,ij,x): s.v[ij[0]%s.n, ij[1]%s.n]=x
def statements(src_lines, ranges):
    out=[]
    for a,b in ranges:
        logical=[]; cur=""
        for l in src_lines[a-1:b]:
            l=re.sub(r"!.*$","",l).strip()
            if l.endswith("&"): cur+=l[:-1]+" "
            else: logical.append(cur+l); cur=""
        for line in logical:
            for st in line.split(";"):
                st=re.sub(r"\s+"," ",st.replace("&"," ")).strip()
                if re.match(r"^\w+\([^()]*\)\s*=",st): out.append(st)
    return out
def to_python(st):
    s=st.lower()
    s=re.sub(r"g%id[xy]c[uv]\([^()]*\)","1.0",s)
    s=re.sub(r"\b(%s)\(([^()]*)\)"%"|".join(ARR), lambda m: "%s[%s]"%(m.group(1),",".join(m.group(2).split(",")[:2])), s)
    return s
def run(mom6_root, scheme, q, uh, vh):
    src=(pathlib.Path(mom6_root)/"src/core/MOM_CoriolisAdv.F90").read_text().splitlines()
    n=q.shape[0]; env={k:Arr(n) for k in ARR}; env.update(c1_12=1/12, c1_24=1/24)
    env["q"].v[:]=q; env["uh"].v[:]=uh; env["vh"].v[:]=vh
    coef,cu,cv=RANGES[scheme]
    for group in ([coef],[[r] for r in cu],[[r] for r in cv]):
        for rs in group:
            code=[compile(to_python(s),"<mom6>","exec") for s in statements(src,rs)]
            assert code or not rs, (scheme, rs)
            for cd in code:
                for i in range(n):
                    for j in range(n):
                        env["i"]=i; env["j"]=j; exec(cd,env)
    return env["cau"].v.copy(), env["cav"].v.copy()
def show(mom6_root):
    src=(pathlib.Path(mom6_root)/"src/core/MOM_CoriolisAdv.F90").read_text().splitlines()
    for s,(a,b,c) in RANGES.items():
        print("==",s)
        for st in statements(src,a+b+c): print("   ",to_python(st))
if __name__=="__main__": show(sys.argv[1])
