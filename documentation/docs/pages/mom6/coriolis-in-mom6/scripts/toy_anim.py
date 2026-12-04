"""Side-by-side step-through of the worked u-point (Chris's comments, 18 Nov). The same stencil drawn twice, in the style
of the enlarged stencil figure. Left: multiply then average (SADOURNY75_ENERGY). Right: average then multiply
(SADOURNY75_ENSTRO). At each step the values in use turn red and are boxed, the others fade, and the matching terms of the
full equation under each panel turn red too. Cell shading (layer thickness) is muted and keyed.

Inputs (q at the two corners, four transports) are read from each run via toy_section.data(); the build stops unless both
results equal toy_section's hand results (the ones checked against the model).
"""
import json
import re
import toy_section as ts

Q = ts.Q
V = ("vW", "vE", "vWs", "vEs")
SRC = "https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/"


def gl(f, a, b, text):
    """Permalink to lines a..b of a pinned MOM6 source file (same commit as the rest of the page)."""
    return f'<a href="{SRC}{f}#L{a}' + (f'-L{b}' if b else '') + f'">{text}</a>'


# the two Sadourny lines of MOM_CoriolisAdv.F90 at the pinned commit (k index dropped)
FORTRAN = {"L": ([("lhs", "CAu = ", 4), ("k", "0.25 * (", None), ("t1", "(q(I,J) * (vh(i+1,J) + vh(i,J)))", 2), ("p", " + ", None),
                  ("t2", "(q(I,J-1) * (vh(i,J-1) + vh(i+1,J-1)))", 3), ("c", ")", None), ("ix", " * IdxCu", (2, 3))], 711, 713),
           "R": ([("lhs", "CAu = ", 4), ("k", "0.125 * ", None), ("ix", "(IdxCu * ", (3,)), ("q", "(q(I,J) + q(I,J-1))", 2),
                  ("x", ") * ", None), ("v", "((vh(i+1,J) + vh(i,J)) + (vh(i,J-1) + vh(i+1,J-1)))", 3)], 718, 719)}
NAMES = ["The goal", "The ingredients", "Step 1", "Step 2", "Step 3: combine", "The comparison"]
NSTEP = 6   # 0 goal, 1 the six inputs, 2 and 3 the two partial operations, 4 the combine, 5 compare


def _panel(pid, d, h0):
    """One stencil panel: the dashed box of the starting-state figure, cells i = 3..6, j = 3..5. Cells i = 4, 5 in row j = 4
    are drawn in full; the outer cells are cut short. Same look as the old enlarged stencil figure."""
    mL, sw, cw, y0, ch, sl = 40, 34, 130, 40, 132, 30
    xc = {3: mL, 4: mL + sw, 5: mL + sw + cw, 6: mL + sw + 2 * cw}       # west edge of each cell
    wc = {3: sw, 4: cw, 5: cw, 6: sw}
    yN, yS = y0, y0 + ch
    yc = {5: (y0 - sl, sl), 4: (y0, ch), 3: (yS, sl)}                    # (top, height) of each row
    ex = xc[5]
    uy = (yN + yS) / 2
    ax = {"vW": xc[4] + cw / 2, "vE": xc[5] + cw / 2, "vWs": xc[4] + cw / 2, "vEs": xc[5] + cw / 2}
    ay = {"vW": yN, "vE": yN, "vWs": yS, "vEs": yS}
    tone = {1200: "h1", 800: "h2", 600: "h3", 400: "h4"}
    o = []
    for j in (5, 4, 3):
        for i in (3, 4, 5, 6):
            o.append(f'<rect class="{tone[int(h0[j-1, i-1])]}" x="{xc[i]}" y="{yc[j][0]}" width="{wc[i]}" height="{yc[j][1]}"/>')
    for i in (3, 4, 5, 6):
        o.append(f'<text class="qs" x="{xc[i]+wc[i]/2}" y="{yS+sl+16}" text-anchor="middle">{"i = " if i in (4, 5) else ""}{i}</text>')
    for j in (5, 4, 3):
        o.append(f'<text class="qs" x="{mL-6}" y="{yc[j][0]+yc[j][1]/2+4}" text-anchor="end">{"j = " if j == 4 else ""}{j}</text>')
    for k in V:   # v-points: triangles at the face midpoints; each transport arrow is drawn through its triangle
        x, y = ax[k], ay[k]
        o.append(f'<polygon class="an-vp" points="{x},{y-7} {x-7},{y+5} {x+7},{y+5}"/>')
    for k in V:   # arrow sits just above its transport label (clear of the v-point), length proportional to the transport
        L = 36 * d[k] / 120.0                      # same scale in both panels: 120 m2/s -> 36 px
        xa = ax[k] + 8 + 4.6 * len(f"{d[k]:.0f}")
        o.append(f'<line class="va" x1="{xa:.1f}" y1="{ay[k]+2:.1f}" x2="{xa:.1f}" y2="{ay[k]+2-L:.1f}" marker-end="url(#anah{pid})"/>')
    # neighbouring corners, used only by the Arakawa schemes: hollow and muted, as in the old stencil figure
    for k, cx, cy in (("qW", xc[4], yN), ("qE", xc[6], yN), ("qSW", xc[4], yS), ("qSE", xc[6], yS)):
        o.append(f'<g id="an-{pid}-nb{k}" class="an-nb"><circle class="qn" cx="{cx}" cy="{cy}" r="4.5"/>'
                 f'<text class="qs" x="{cx}" y="{cy-10}" text-anchor="middle">{d[k]/Q:.3f}</text></g>')
    def label(key, x, y, text, anchor, cls):
        wbox = 9.5 * len(text) + 10
        bx = x - 5 if anchor == "start" else x - wbox / 2
        bt = "an-box-q" if "an-qv" in cls else "an-box-v"
        o.append(f'<rect id="an-{pid}-{key}-b" class="an-box {bt}" x="{bx}" y="{y-17}" width="{wbox}" height="23" rx="4"/>'
                 f'<text id="an-{pid}-{key}" class="{cls} an-v" x="{x}" y="{y}" text-anchor="{anchor}">{text}</text>')
    for k, yy in (("qN", yN), ("qS", yS)):
        o.append(f'<circle id="an-{pid}-{k}-d" class="qm an-dot" cx="{ex}" cy="{yy}" r="9"/>')
        label(k, ex, yy - 13, f"{d[k]/Q:.3f}", "middle", "an-qv")
    for k in V:
        label(k, ax[k] + 8, ay[k] + 17, f"{d[k]:.0f}", "start", "vl an-tv")
    o.append(f'<rect id="an-{pid}-u" class="um an-u" x="{ex-6}" y="{uy-6}" width="12" height="12"/>'
             f'<text class="ul" x="{ex+10}" y="{uy+5}">u</text>')
    o.append(f'<text id="an-{pid}-res" class="an-res" x="{ex+28}" y="{uy+7}"></text>')
    return o, dict(W=xc[6] + sw + 6, H=yS + sl + 24)


def anim(h0):
    e, z = ts.data("SADOURNY75_ENERGY"), ts.data("SADOURNY75_ENSTRO")
    qof = lambda d, k: (d["qN"] if k in ("vW", "vE") else d["qS"]) / Q
    pN, pS = qof(e, "vW") * (e["vW"] + e["vE"]), qof(e, "vWs") * (e["vWs"] + e["vEs"])
    en = (pN + pS) / 4
    qm = (z["qN"] + z["qS"]) / (2 * Q)          # ENSTRO from its own run's fields (differ from toy-energy's in the 7th figure)
    vm = sum(z[k] for k in V) / 4
    ez = qm * vm
    for mine, ref in ((en, e["hand"] / Q), (ez, z["hand"] / Q)):
        assert abs(mine - ref) <= 1e-9 * abs(ref), (mine, ref)
    mE, mZ = e["model"] / 1e-5, z["model"] / 1e-5
    f3 = lambda d, k: f"{d[k]/Q:.3f}"
    f0 = lambda d, k: f"{d[k]:.0f}"

    # equations: list of (term id, text); ids are what each step highlights
    Qs = lambda t: f'<span class="eq-q">{t}</span>'
    Vs = lambda t: f'<span class="eq-v">{t}</span>'
    eqL = [("o", "("), ("t1", f"{Qs(f3(e,'qN'))} × ({Vs(f0(e,'vW'))} + {Vs(f0(e,'vE'))})"), ("p", " + "),
           ("t2", f"{Qs(f3(e,'qS'))} × ({Vs(f0(e,'vWs'))} + {Vs(f0(e,'vEs'))})"), ("c", ") ÷ 4"), ("r", f" = {en:.1f}")]
    eqR = [("t1", f"½ ({Qs(f3(z,'qN'))} + {Qs(f3(z,'qS'))})"), ("x", " × "),
           ("t2", "¼ (" + " + ".join(Vs(f0(z, k)) for k in V) + ")"), ("r", f" = {ez:.1f}")]
    # per step: which picture values are in use, which equation terms are in use, which are done, result text
    allvals = ["qN", "qS"] + list(V)
    plan = {
        "L": [dict(use=[], eq_use=[], eq_done=[], res="f v = ?"),
              dict(use=allvals, eq_use=[], eq_done=[], res=""),
              dict(use=["qN", "vW", "vE"], eq_use=["t1"], eq_done=[], res=""),
              dict(use=["qS", "vWs", "vEs"], eq_use=["t2"], eq_done=[], res=""),
              dict(use=[], eq_use=["r"], eq_done=["o", "t1", "p", "t2", "c"], res=f"{en:.1f}"),
              dict(use=[], eq_use=[], eq_done=["o", "t1", "p", "t2", "c", "r"], res=f"{en:.1f}")],
        "R": [dict(use=[], eq_use=[], eq_done=[], res="f v = ?"),
              dict(use=allvals, eq_use=[], eq_done=[], res=""),
              dict(use=["qN", "qS"], eq_use=["t1"], eq_done=[], res=""),
              dict(use=list(V), eq_use=["t2"], eq_done=[], res=""),
              dict(use=[], eq_use=["r"], eq_done=["t1", "x", "t2"], res=f"{ez:.1f}"),
              dict(use=[], eq_use=[], eq_done=["t1", "x", "t2", "r"], res=f"{ez:.1f}")],
    }
    caps = {
        "L": ["the goal: f v at the u-point", "the six numbers it may use",
              f"the north corner's q ({f3(e,'qN')}) times each of the two transports beside it ({f0(e,'vW')} and {f0(e,'vE')}): "
              f"{f3(e,'qN')} × ({f0(e,'vW')} + {f0(e,'vE')}) = {pN:.0f}",
              f"the same for the south corner: {f3(e,'qS')} × ({f0(e,'vWs')} + {f0(e,'vEs')}) = {pS:.0f}",
              f"four q × transport products in all, adding to {pN+pS:.0f}; dividing by 4 averages them: {en:.1f}", f"model: {mE:.4f} × 10⁻⁵ m s⁻²"],
        "R": ["the same goal", "the same six numbers", f"average the two q's: {qm:.3f}",
              f"average the four transports: {vm:.1f}",
              f"multiply: {qm:.3f} × {vm:.1f} = {ez:.1f}", f"model: {mZ:.4f} × 10⁻⁵ m s⁻²"],
    }
    shared = ["The goal: f v at the u-point (the square, red here). The model stores no v there, so it estimates f v from "
              "nearby values. Here f v = 10⁻⁴ × 0.1 = 10⁻⁵ m s⁻², which is 100 in this figure's units.",
              "The ingredients: q = f/h at the two corners (gold, 10⁻⁷ m⁻¹ s⁻¹) and the transport v h through the four faces "
              "beside the u-point (blue, m² s⁻¹). Each q × transport is roughly f v, as h roughly cancels. The two schemes differ "
              "only in the order they combine these six numbers.",
              "The values in use are highlighted in the picture, the equation and the code.",
              "The other half.", "Combine: the result appears at the u-point.",
              f"Same six numbers, different order: {en:.1f} (exactly right) against {ez:.1f}. The gap, ¼ (q₁ − q₂)(V₁ − V₂), "
              "vanishes when the two corners have the same q."]

    title = {"L": "Multiply, then average", "R": "Average, then multiply"}
    titleh = {"L": '<span class="an-w mu">① Multiply</span>, then <span class="an-w av">② average</span>',
              "R": '<span class="an-w av">① Average</span>, then <span class="an-w mu">② multiply</span>'}
    sub = {"L": "SADOURNY75_ENERGY", "R": "SADOURNY75_ENSTRO"}
    panels = []
    for pid, d, eq in (("L", e, eqL), ("R", z, eqR)):
        o, g = _panel(pid, d, h0)
        svg = (f'<svg viewBox="0 0 {g["W"]} {g["H"]}" class="an-svg stencil" role="img" aria-label="{title[pid]} at the worked u-point">'
               f'<defs><marker id="anah{pid}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
               '<path class="ahp" d="M0,0 L10,5 L0,10 z"/></marker></defs>'
               + "".join(o) + "</svg>")
        T = dict(eq)
        sp = lambda i: f'<span id="an-{pid}-e-{i}" class="an-eq{" an-res-c" if i == "r" else ""}">{T[i]}</span>'
        # under-brackets numbered in order of operations, coloured like the verbs in the title
        br = lambda kind, num, verb, inner: (f'<span class="an-br {kind}"><span class="an-bt">{inner}</span>'
                                             f'<span class="an-bl">{num} {verb}</span></span>')
        if pid == "L":
            eqh = (br("av", "②", "average", sp("o") + br("mu", "①", "multiply", sp("t1")) + sp("p")
                      + br("mu", "①", "multiply", sp("t2")) + sp("c")) + sp("r"))
        else:
            eqh = br("mu", "②", "multiply", br("av", "①", "average", sp("t1")) + sp("x")
                     + br("av", "①", "average", sp("t2"))) + sp("r")
        fparts, fa, fb = FORTRAN[pid]
        tok = lambda t: re.sub(r"(vh\([^()]*\)|IdxCu)", r'<span class="eq-v">\1</span>',
                               re.sub(r"(?<![a-z])(q\([^()]*\))", r'<span class="eq-q">\1</span>', t))
        ftx = "".join(f'<span id="an-{pid}-c-{i}" class="an-cs{" an-res-c" if i == "lhs" else ""}">{tok(t)}</span>'
                      for i, t, _ in fparts)
        code = (f'<div class="an-f">{gl("MOM_CoriolisAdv.F90", fa, fb, f"MOM_CoriolisAdv.F90, lines {fa}–{fb}")}'
                f'<code>{ftx}</code></div>')
        panels.append(f'<div class="an-p1"><div class="an-t">{titleh[pid]} '
                      f'{gl("MOM_CoriolisAdv.F90", fa, fb, f"<code>{sub[pid]}</code>")}</div>{svg}'
                      f'<div class="an-eqrow">{eqh}</div>{code}</div>')
    # frames: for every element id, its state per step: h (in use), n (normal), f (faded); equations: h, d (done), w (waiting)
    states = {}
    for pid, eq in (("L", eqL), ("R", eqR)):
        for k in allvals:
            states[f"{pid}-{k}"] = [("h" if k in plan[pid][s]["use"] else "f" if s in (2, 3) else "n")
                                    for s in range(NSTEP)]
        for i, _ in eq:
            # brackets and operators never fade (Chris could not see the opening bracket); only number terms wait faintly
            structural = i in ("o", "p", "c", "x")
            states[f"{pid}-e-{i}"] = [("h" if i in plan[pid][s]["eq_use"] else "d" if (structural or i in plan[pid][s]["eq_done"])
                                       else "w") for s in range(NSTEP)]
        states[f"{pid}-res"] = [("h" if s in (0, 4) else "n") for s in range(NSTEP)]
        states[f"{pid}-u"] = [("h" if s in (0, 4) else "n") for s in range(NSTEP)]
        for i, _, hs in FORTRAN[pid][0]:
            hset = hs if isinstance(hs, tuple) else (hs,)
            states[f"{pid}-c-{i}"] = [("h" if s in hset else "n") for s in range(NSTEP)]
        for k in ("qW", "qE", "qSW", "qSE"):
            states[f"{pid}-nb{k}"] = [("f" if 1 <= s <= 4 else "n") for s in range(NSTEP)]
    res = {pid: [plan[pid][s]["res"] for s in range(NSTEP)] for pid in "LR"}
    data = json.dumps({"names": NAMES, "states": states, "res": res, "caps": caps, "shared": shared}, ensure_ascii=False)
    css = """<style>
.an-wrap{max-width:800px;margin:0 auto;--hl:#c62828;--qg:#e0a100;--mu:#7b3fa0;--av:#00796b}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .an-wrap{--hl:#ff8a80;--qg:#ffcf5a;--mu:#ce93d8;--av:#4db6ac}}
:root[data-theme="dark"] .an-wrap{--hl:#ff8a80;--qg:#ffcf5a;--mu:#ce93d8;--av:#4db6ac}
.an-svg .qm{fill:var(--qg);stroke:var(--card);stroke-width:2.5}.an-wrap .sw.qm{background:var(--qg)}
.an-nb{transition:opacity .3s}[data-s="f"].an-nb{opacity:.2}
.an-row{display:flex;flex-wrap:wrap;gap:12px 24px;justify-content:center}
.an-p1{flex:1 1 300px;max-width:370px}
.an-t{font:600 .92rem system-ui,sans-serif;color:var(--fg);text-align:center;margin-bottom:2px}
.an-t code{display:block;font-size:.72rem;color:var(--mut);font-weight:500}
.an-svg{width:100%;display:block;font:600 15px system-ui,sans-serif}
.an-dot{transition:stroke .3s,fill .3s}
[data-s="h"].an-u{fill:var(--hl)}.an-u{transition:fill .3s}
.an-v{transition:fill .3s,opacity .3s}
.an-qv{fill:var(--fg);font-size:16px}
.an-svg .an-box{fill:none;stroke-width:2;opacity:0;transition:opacity .3s}.an-svg .an-box-q{stroke:var(--gold)}.an-svg .an-box-v{stroke:var(--acc)}
.an-svg{max-width:none}
.an-title{font:700 1rem system-ui,sans-serif;color:var(--fg);text-align:center;margin:4px 0 2px}
.an-sub{font:.85rem/1.45 system-ui,sans-serif;color:var(--mut);text-align:center;max-width:640px;margin:0 auto 6px}
.an-leg{justify-content:center;margin:4px 0 10px}
[data-s="h"].an-qv{fill:var(--gold)}[data-s="h"].an-tv{fill:var(--acc)}[data-s="f"].an-v{opacity:.3}
.an-svg [data-s="h"].an-box{opacity:1}
[data-s="h"].an-dot{stroke:var(--fg);stroke-width:2.5}
.an-res{fill:var(--fg);font-size:21px;font-weight:700;paint-order:stroke;stroke:var(--card);stroke-width:5px;transition:fill .3s}
[data-s="h"].an-res{fill:var(--hl)}
.an-eqrow{font:500 .86rem system-ui,sans-serif;text-align:center;margin:6px 0 0;line-height:1.4;display:flex;flex-wrap:wrap;
 justify-content:center;align-items:flex-start;gap:0 2px}
.an-br{display:inline-flex;flex-direction:column;align-items:center;vertical-align:top}
.an-bt{display:inline-flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;padding:0 3px 2px;
 border:2px solid;border-top:none;border-radius:0 0 7px 7px;margin:0 1px}
.an-bl{font-size:.72rem;font-weight:700;margin:1px 0 2px;white-space:nowrap}
.an-br .an-br{margin:0 6px}
#an-L-e-o,#an-L-e-c,#an-L-e-p,#an-R-e-x{font-weight:700;padding:0 2px}
.mu>.an-bt{border-color:var(--mu)}.mu>.an-bl,.an-w.mu{color:var(--mu)}
.av>.an-bt{border-color:var(--av)}.av>.an-bl,.an-w.av{color:var(--av)}
.an-w{font-weight:700}
[data-s="h"] .eq-q,[data-s="h"] .eq-v,[data-s="h"].an-res-c{font-weight:800;border-radius:3px;padding:0 2px}
[data-s="h"] .eq-q{background:color-mix(in srgb,var(--gold) 20%,transparent)}
[data-s="h"] .eq-v{background:color-mix(in srgb,var(--acc) 16%,transparent)}
[data-s="h"].an-res-c{background:color-mix(in srgb,var(--hl) 14%,transparent)}
.an-bl,.an-bt{transition:opacity .4s,border-color .4s}.an-run .an-bl{opacity:.9}.an-run .mu>.an-bt{border-color:color-mix(in srgb,var(--mu) 90%,transparent)}.an-run .av>.an-bt{border-color:color-mix(in srgb,var(--av) 90%,transparent)}
.an-vp{fill:var(--card);stroke:var(--fg);stroke-width:1.5}
.an-f{font:.72rem/1.35 system-ui,sans-serif;color:var(--mut);text-align:center;margin:4px 0 0}.an-f code{display:block;font-size:.7rem;white-space:normal;overflow-wrap:anywhere;margin-top:2px}.an-t a{text-decoration:none}.an-t a code{text-decoration:underline dotted}
.an-eq{transition:color .3s,opacity .3s}
[data-s="w"].an-eq{opacity:.3;color:var(--fg)}[data-s="d"].an-eq{color:var(--fg)}
[data-s="h"].an-eq{font-weight:700}[data-s="h"].an-eq .eq-q{color:var(--gold)}[data-s="h"].an-eq .eq-v{color:var(--acc)}
[data-s="h"].an-eq.an-res-c{color:var(--hl)}
.an-cs{transition:color .3s}[data-s="h"].an-cs{font-weight:700;color:var(--fg)}[data-s="h"].an-cs .eq-q{color:var(--gold)}
[data-s="h"].an-cs .eq-v{color:var(--acc)}[data-s="h"].an-cs.an-res-c{color:var(--hl)}
.an-banner{border:1px solid var(--line);border-left:5px solid var(--hl);border-radius:8px;background:var(--card);padding:8px 12px 10px;margin:4px auto 12px;max-width:760px}
.an-banner .cctl{margin-top:0}
.an-bh{font:700 1.05rem system-ui,sans-serif;color:var(--fg);margin:6px 0 2px}
.an-banner .an-cap{font:.95rem/1.45 system-ui,sans-serif;color:var(--fg);margin:0 0 6px;min-height:2.9em}
.an-bcols{display:flex;flex-wrap:wrap;gap:4px 24px;font:.9rem/1.4 system-ui,sans-serif;color:var(--fg)}.an-bcols>div{flex:1 1 280px}
.an-key{display:flex;flex-wrap:wrap;gap:4px 12px;justify-content:center;font:.78rem system-ui,sans-serif;color:var(--mut);margin-top:6px}
.an-key span{display:inline-flex;align-items:center;gap:4px}.an-key i{display:inline-block;width:14px;height:10px}
.an-n{font:.82rem system-ui,sans-serif;color:var(--mut);min-width:6.5em;text-align:center}
.an-cap{min-height:2.8em}
@media (prefers-reduced-motion:reduce){.an-v,.an-box,.an-dot,.an-eq,.an-res{transition:none}}
</style>"""
    js = """<script>(function(){var r=document.getElementById('toyanim');if(!r)return;
var D=JSON.parse(r.querySelector('.an-data').textContent),n=D.shared.length,k=0,t=null;
var cap=r.querySelector('.an-cap'),lab=r.querySelector('.an-n'),pl=r.querySelector('.an-play'),sl=r.querySelector('.an-slide');
function set(id,s){var el=document.getElementById('an-'+id);if(el)el.setAttribute('data-s',s);
var b=document.getElementById('an-'+id+'-b');if(b)b.setAttribute('data-s',s);var d=document.getElementById('an-'+id+'-d');if(d)d.setAttribute('data-s',s);}
function show(s){k=Math.max(0,Math.min(n-1,s));for(var id in D.states)set(id,D.states[id][k]);
['L','R'].forEach(function(p){document.getElementById('an-cap-'+p).textContent=D.caps[p][k];
document.getElementById('an-'+p+'-res').textContent=D.res[p][k];});
cap.textContent=D.shared[k];lab.textContent=(k+1)+' / '+n;r.classList.toggle('an-run',k>0);sl.value=k;r.querySelector('.an-bh').textContent=D.names[k];
r.querySelector('.an-bcols').style.visibility=(D.caps.L[k]?'visible':'hidden');}
function stop(){if(t){clearInterval(t);t=null;}pl.textContent='▶ play';}
sl.oninput=function(){stop();show(+sl.value)};
pl.onclick=function(){if(t){stop();return;}if(k==n-1)show(0);pl.textContent='❚❚ pause';
t=setInterval(function(){if(k>=n-1){stop();return;}show(k+1);},3500);};
show(0);})();</script>"""
    key = ('<div class="legend an-leg">'
           '<span><i class="sw qm"></i>q = (f + ζ)/h at the two corners beside the u-point; f/h here (10⁻⁷ m⁻¹ s⁻¹)</span>'
           '<span><i class="sw qn"></i>neighbouring corners (Arakawa schemes only)</span>'
           '<span><i class="sw va"></i>northward transport v·h through a face (m² s⁻¹)</span>'
           '<span><i class="sw um"></i>u-point (on an east/west face)</span>'
           '<span><svg width="14" height="12" viewBox="0 0 14 12" aria-hidden="true"><polygon class="an-vp" points="7,1 1,11 13,11"/></svg>'
           'v-point (on a north/south face), where v and the transport are stored</span>'
           '<span>thickness: <i class="sw h1"></i>1200 <i class="sw h2"></i>800 <i class="sw h3"></i>600 '
           '<i class="sw h4"></i>400 m</span></div>')
    head = ('<div class="an-title">Estimating the Coriolis term \\(f v\\) at one \\(u\\)-point, two ways</div>'
            '<p class="an-sub">On MOM6\'s grid \\(q\\) sits at the corners, the transports on the north and south faces, and '
            '\\(f v\\) is wanted at the \\(u\\)-point, so a product has to be interpolated, and the order matters. Only \\(f v\\) '
            'is shown: its partner \\(f u\\) is built the same way but is zero here, because \\(u = 0\\).</p>')
    links = ('<p class="src">Where the ingredients come from in the code (all at the pinned commit): '
             + gl("MOM_CoriolisAdv.F90", 525, 532, "q is built at lines 525–532") + ' (absolute vorticity f + ζ divided by the '
             'mean thickness around the corner); ' + gl("MOM_CoriolisAdv.F90", 148, None, "vh is the model's transport") +
             ' (line 148); ' + gl("MOM_grid.F90", 99, None, "IdxCu = 1/Δx") + ' (MOM_grid.F90, line 99), one over the grid '
             'spacing at the u-point. The code\'s vh is v·h·Δx, the volume through the whole face, so multiplying by IdxCu turns it '
             'back into v·h, the per-metre transport this figure shows; that is why IdxCu lights up with the transports. Finally, '
             + gl("MOM_CoriolisAdv.F90", 884, 895, "the BOUND_CORIOLIS clamp") + ' (lines 884–895) runs after either scheme, '
             'but is off in this toy.</p>')
    return (f'<div class="fig figsvg an-wrap" id="toyanim"><div class="mockbadge realbadge">Worked example · the two orders side by side</div>'
            f'{css}{head}{key}'
            f'<div class="an-banner" aria-live="polite">'
            f'<div class="cctl"><button type="button" class="an-play">▶ play</button>'
            f'<input class="an-slide" type="range" min="0" max="{NSTEP-1}" step="1" value="0" aria-label="step">'
            f'<span class="an-n">1 / {NSTEP}</span></div>'
            f'<div class="an-bh">{NAMES[0]}</div><p class="an-cap">{shared[0]}</p>'
            '<div class="an-bcols"><div><b class="an-w mu">Left</b> <span id="an-cap-L"></span></div>'
            '<div><b class="an-w av">Right</b> <span id="an-cap-R"></span></div></div></div>'
            f'<div class="an-row">{"".join(panels)}</div>'
            f'<script type="application/json" class="an-data">{data}</script>'
            '<p class="src">Results in 10⁻⁷ m s⁻², q in 10⁻⁷ m⁻¹ s⁻¹, transports in m² s⁻¹. Where these six numbers come from is shown in the <a href="#toy-orders">tiny-ocean example</a> later in this section; there the results are also checked by hand against the compiled model. Drawn by <code>scripts/toy_anim.py</code>.</p>'
            + links + '</div>' + js)
