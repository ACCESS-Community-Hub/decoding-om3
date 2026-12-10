"""Appendix E: how the Tasman Sea runs' MOM6 settings differ from the global ACCESS-OM3 configurations they were matched to.

Compares the parameter files MOM6 writes at run time, MOM_parameter_doc.all (every parameter it read, defaults
included; layout and debugging parameters are in other files and are left out), for three pairs:

  1/4°   tasman_ryf_4th-enstro/output000   against  the global 25 km run used in §6 (OM3_25KM_CONTROL, output020;
                                                     output020-024 are checked to be identical)
  1/10°  tasman_ryf_10th-enstro/output000  against  dev-MC_8km_jra_ryf, docs/MOM_parameter_doc.all (written by the model)
  1/20°  tasman_ryf_20th-enstro/output000  against  the same

plus, for the record, the 25 km branch the 1/4° physics was copied from (dev-MC_25km_jra_ryf) against that global run.
The access-om3-configs commits are the ones the Tasman set-up copied from, read from the comment it left in each
run's MOM_override ("from access-om3-configs dev25 (f05e442) ..."). Besides MOM6 parameters it compares the vertical
levels (from the vertical-grid files), the coupling (nuopc.runconfig, nuopc.runseq, input.nml), the forcing and the
executable.

Every differing parameter is put in one group by the rules in GROUPS. A parameter that no rule matches stops the
script, so nothing is left out silently.

Usage (from scripts/; CORIOLIS_TASMAN_ARCHIVE and CORIOLIS_25KM_CONTROL as for tasman_compare.py and om3_25km.py,
CORIOLIS_OM3_CONFIGS a clone of github.com/ACCESS-NRI/access-om3-configs with the dev-MC_25km_jra_ryf and
dev-MC_8km_jra_ryf branches fetched):
  python setup_diff.py [--json ../data/setup_diff.json]   # compare, print a summary, write the JSON
  python setup_diff.py --markdown                          # print Appendix E as it appears in index.md, from the JSON
"""
import json, re, subprocess, sys
import numpy as np
import netCDF4 as nc
import yaml
from pathlib import Path
import paths

OUT = paths.DATA / "setup_diff.json"
RES = [("4th", "1/4°"), ("10th", "1/10°"), ("20th", "1/20°")]

# ---------------------------------------------------------------------------------------------------------------
# Groups. "physics" groups are shown as table rows; the rest are summarised. Rules are tried in order; a rule is
# (group, regex on the parameter name) or (group, "module:" + regex on the MOM6 module that logged it).
# ---------------------------------------------------------------------------------------------------------------
GROUPS = [
    # physics and numerics that act on the compared years
    ("eos", r"^(EQN_OF_STATE|USE_CONTEMP_ABSSAL|EOS_QUADRATURE|TFREEZE_.*|DTFREEZE_.*|SALT_RESTORE_VARIABLE)$"),
    ("mixing", r"^(KD|KD_KAPPA_SHEAR_0|KD_MIN_TR|KD_TRUNC_KAPPA_SHEAR)$"),
    ("timestep", r"^(DT|DT_THERM|DT_TRACER_ADVECT)$"),
    ("seaice", r"^(USE_RIGID_SEA_ICE|SEA_ICE_.*|DYNAMIC_SURFACE_PRESSURE|CONST_DYN_PSURF|DEPTH_MIN_DYN_PSURF|"
               r"ICE_LENGTH_DYN_PSURF|MAX_P_SURF)$"),
    # regional: only exist, or only differ, because the domain is a box with open edges
    ("regional", r"OBC|^BRUSHCUTTER_MODE$|^USE_(DYED_CHANNEL|FILE|KELVIN_WAVE|SHELFWAVE|TIDAL_BAY)_OBC$"),
    ("bugfix", r"_BUG$"),
    ("regional", r"^(NIGLOBAL|NJGLOBAL|REENTRANT_X|TRIPOLAR_N|MINIMUM_DEPTH|CHANNEL_.*|FATAL_UNUSED_CHANNEL_WIDTHS)$"),
    ("passive", r"^(DO_IDEAL_AGE.*|DO_IDEAL_VINTAGE|DO_BL_RESIDENCE|USE_IDEAL_AGE_TRACER|AGE_IC_.*|USE_REAL_BL_DEPTH|"
                r"TRACERS_MAY_REINIT|USE_generic_tracer|GENERIC_TRACER_.*)$"),
    ("initial", "module:MOM_initialize_layers_from_Z|MOM_state_initialization"),
    ("files", r"_FILE$|^(INPUTDIR|ALE_COORDINATE_CONFIG|DIAG_COORD_DEF_Z)$"),
    # no effect on the compared years
    ("startup", r"^CFL_TRUNCATE_START$"),
    ("output", r"^(DIAG_COORD.*|NUM_DIAG_COORDS|REGRIDDING_ANSWER_DATE|HREF_FOR_MLD|SAVE_INITIAL_CONDS|"
               r"PARALLEL_RESTARTFILES)$"),
]
PHYSICS = ["eos", "bugfix", "mixing", "timestep", "vgrid", "seaice"]

# Rows of the physics tables: (row label, parameters it stands for, plain meaning). The first parameter's values are
# shown; the others follow from it and are listed in the JSON.
ROWS = [
    ("`EQN_OF_STATE`", ["EQN_OF_STATE", "EOS_QUADRATURE"],
     "the formula for density from temperature, salinity and pressure"),
    ("`USE_CONTEMP_ABSSAL`", ["USE_CONTEMP_ABSSAL", "SALT_RESTORE_VARIABLE"],
     "False: temperature and salinity are potential temperature and practical salinity, the variables of the boundary "
     "data; True: Conservative Temperature and Absolute Salinity (TEOS-10). Tasman's surface-salinity restoring file is "
     "converted to match"),
    ("`TFREEZE_FORM`", ["TFREEZE_FORM", "TFREEZE_S0_P0", "TFREEZE_S_IS_PRACS", "TFREEZE_T_IS_POTT", "DTFREEZE_DS",
                        "DTFREEZE_DP"],
     "the formula for the freezing point (matters only where water reaches it; none does in the Tasman Sea)"),
    ("`RHO_PGF_REF_BUG`", ["RHO_PGF_REF_BUG"],
     "True keeps an old error: two reference densities swapped in a few places in the pressure-gradient force"),
    ("`VERTEX_SHEAR_VISCOSITY_BUG`", ["VERTEX_SHEAR_VISCOSITY_BUG"],
     "True keeps an old error: the shear-driven viscosity is set to zero at corner points on coastlines"),
    ("`EPBL_MLD_ITER_BUG`", ["EPBL_MLD_ITER_BUG"],
     "True keeps an old error in the iteration that finds the mixed-layer depth (surface mixing scheme)"),
    ("`MLE%BODNER_HMIN_BUG`", ["MLE%BODNER_HMIN_BUG"],
     "True keeps an old error: layer thicknesses in the mixed-layer eddy scheme are not kept above a minimum"),
    ("`KD`", ["KD", "KD_KAPPA_SHEAR_0", "KD_MIN_TR", "KD_TRUNC_KAPPA_SHEAR"],
     "background vertical diffusivity, m² s⁻¹ (three smaller limits scale with it)"),
    ("`DT`", ["DT"], "dynamics (baroclinic) time step, s"),
    ("`DT_TRACER_ADVECT`", ["DT_TRACER_ADVECT"], "time step for moving temperature and salinity around, s"),
    ("coupling step", ["@coupling"], "how often the ocean exchanges fluxes with the atmosphere, runoff (and ice), s"),
    ("vertical levels", ["@vgrid"], "75 levels in both, from the regional template for Tasman"),
    ("`USE_RIGID_SEA_ICE`", ["USE_RIGID_SEA_ICE", "SEA_ICE_MEAN_DENSITY", "SEA_ICE_RIGID_MASS", "SEA_ICE_VISCOSITY",
                             "DYNAMIC_SURFACE_PRESSURE", "CONST_DYN_PSURF", "DEPTH_MIN_DYN_PSURF",
                             "ICE_LENGTH_DYN_PSURF", "MAX_P_SURF"],
     "thick sea ice resists vertical motion of the surface beneath it (acts only under sea ice; none in the Tasman box)"),
]


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout


def parse_doc(text):
    """MOM_parameter_doc.all -> {name: (value, module)}. Names inside a block (MLE% ... %MLE) get the block prefix."""
    d, blk, mod = {}, [], ""
    for line in text.splitlines():
        m = re.match(r"! === module (\S+) ===", line)
        if m:
            mod = m.group(1)
        s = line.split("!")[0].strip()
        if not s:
            continue
        if s.endswith("%") and "=" not in s:
            blk.append(s[:-1])
        elif s.startswith("%"):
            blk.pop()
        elif "=" in s:
            k, v = s.split("=", 1)
            d.setdefault("%".join(blk + [k.strip()]), (v.strip(), mod))
    return d


def same(a, b):
    if a is None or b is None:
        return a is b
    try:
        return np.allclose([float(x.replace("D", "E")) for x in a.split(",")],
                           [float(x.replace("D", "E")) for x in b.split(",")], rtol=1e-12, atol=0)
    except ValueError:
        return a.strip('"').upper() == b.strip('"').upper()


def group(k, mod):
    for g, rule in GROUPS:
        if rule.startswith("module:"):
            if re.fullmatch(rule[7:], mod):
                return g
        elif re.search(rule, k):
            return g
    sys.exit(f"setup_diff.py: no group for {k} ({mod}); add a rule to GROUPS")


def vgrid(path):
    with nc.Dataset(path) as d:
        z = np.asarray(d["zi" if "zi" in d.variables else "zeta"][:], float)
    return {"file": "/".join(Path(path).parts[-3:]), "levels": len(z) - 1, "top_dz": round(z[1] - z[0], 2), "bottom": round(z[-1], 1),
            "levels_top_100m": int((z[1:] <= 100).sum())}


def inputs(cfg_text):
    return [str(x) for x in (yaml.safe_load(cfg_text).get("input") or [])]


def exe(manifest_text):
    """Executable and the access-mom6 version in its spack spec."""
    full = re.search(r"fullpath:\s*(\S+)", manifest_text).group(1)
    prefix = full.split("/bin/")[0]
    try:
        spec = open(f"{prefix}/.spack/spec.json").read()
        mom6 = re.search(r'"name":\s*"access-mom6",\s*"version":\s*"([^"]+)"', spec).group(1)
    except (OSError, AttributeError):
        mom6 = "?"
    return {"exe": full.split("/")[-1], "spack_prefix": prefix.split("/")[-1], "access_mom6": mom6}


def runconfig(text):
    d = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\w+)\s*[=:]\s*(.*?)\s*(#.*)?$", line)
        if m:
            d.setdefault(m.group(1), m.group(2))
    return d


def setup(reader, label):
    """Everything compared for one configuration. reader(name) returns the text of a file in its run/config folder."""
    cfg = reader("config.yaml")
    rc, seq = runconfig(reader("nuopc.runconfig")), reader("nuopc.runseq")
    vg = [p for p in inputs(cfg) if p.endswith("vgrid.nc")]
    if not vg:                                                     # Tasman: vgrid.nc sits in the input folder
        vg = [f"{p}/vgrid.nc" for p in inputs(cfg) if "/tasman/inputs/" in p]
    nml = reader("input.nml")
    return {"label": label, "doc": parse_doc(reader("MOM_parameter_doc.all")),
            "coupling_dt": int(re.search(r"^@(\d+)", seq, re.M).group(1)),
            "components": rc.get("component_list"), "ice": rc.get("ICE_model"),
            "runoff_map": rc.get("rof2ocn_liq_rmapname"), "runoff_ice_spread": rc.get("rof2ocn_ice_spread", "unset"),
            "freshwater_rescaled": "med_phases_scalefreshwater_run" in seq,
            "bgc": "do_generic_WOMBATlite=.true." in nml.replace(" ", ""),
            "forcing": [p for p in inputs(cfg) if "JRA-55" in p],
            "vgrid": vgrid(vg[0]), "exe": exe(reader("manifests/exe.yaml"))}


def from_dir(d, label):
    return setup(lambda name: (d / name).read_text(), f"{label} ({d.parent.name}/{d.name})")


def from_git(repo, commit, label):
    return setup(lambda name: git(repo, "show", f"{commit}:{name if name != 'MOM_parameter_doc.all' else 'docs/' + name}"),
                 f"{label} (access-om3-configs {commit[:7]})")


def compare(t, g):
    """Differences between setups t (Tasman, or the dev branch) and g (global)."""
    rows, other = [], {}
    keys = sorted(set(t["doc"]) | set(g["doc"]))
    diff = {}
    for k in keys:
        a, b = t["doc"].get(k, (None, "")), g["doc"].get(k, (None, ""))
        if not same(a[0], b[0]):
            diff[k] = {"tasman": a[0], "global": b[0], "group": group(k, a[1] or b[1])}
    extra = {"@coupling": (str(t["coupling_dt"]), str(g["coupling_dt"])),
             "@vgrid": tuple(f'top level {v["top_dz"]:.1f} m; {v["levels_top_100m"]} levels in the upper 100 m; '
                             f'bottom {v["bottom"]:.0f} m' for v in (t["vgrid"], g["vgrid"]))}
    for label, ks, meaning in ROWS:              # every row, with both values, so the tables can say "same"
        if ks[0].startswith("@"):
            a, b = extra[ks[0]]
            rows.append({"row": label, "tasman": a, "global": b, "meaning": meaning, "params": [], "differs": a != b,
                         "group": "timestep" if ks[0] == "@coupling" else "vgrid"})
            continue
        hit = [k for k in ks if k in diff]
        rows.append({"row": label, "tasman": t["doc"].get(ks[0], ("(not read)",))[0],
                     "global": g["doc"].get(ks[0], ("(not read)",))[0], "meaning": meaning, "params": hit,
                     "differs": bool(hit), "group": group(ks[0], "")})
    shown = {k for r in rows for k in r["params"]}
    loose = [k for k in diff if diff[k]["group"] in PHYSICS and k not in shown]
    if loose:
        sys.exit(f"setup_diff.py: physics differences with no row in ROWS: {loose}")
    for k, v in diff.items():
        if v["group"] not in PHYSICS:
            other.setdefault(v["group"], []).append(k)
    coupling = {k: [t[k], g[k]] for k in ["components", "ice", "runoff_map", "runoff_ice_spread", "freshwater_rescaled",
                                           "bgc", "forcing", "exe"] if t[k] != g[k]}
    return {"physics": rows, "other": other, "coupling": coupling, "all": diff,
            "vgrid": [t["vgrid"], g["vgrid"]]}


def main():
    arch, ctl, repo = paths.TASMAN_ARCHIVE, paths.OM3_25KM_CONTROL, paths.OM3_CONFIGS
    tas = {r: arch / f"tasman_ryf_{r}-enstro/output000" for r, _ in RES}
    src = {}
    for r in tas:
        m = re.search(r"from access-om3-configs (\S+) \((\w+)\)", (tas[r] / "MOM_override").read_text())
        src[r] = (m.group(1), git(repo, "rev-parse", m.group(2)).strip())
    first, last = (ctl / "output020/MOM_parameter_doc.all").read_text(), (ctl / "output024/MOM_parameter_doc.all").read_text()
    assert first == last, "global 25 km run: parameters changed between output020 and output024"
    glob25 = from_dir(ctl / "output020", "global 25 km run")
    dev = {c: from_git(repo, c, f"dev-MC_{'25' if b == 'dev25' else '8'}km_jra_ryf") for b, c in set(src.values())}
    out = {"compared": "MOM_parameter_doc.all (every non-layout, non-debugging parameter MOM6 read, defaults included), "
                       "vertical-grid files, nuopc.runconfig, nuopc.runseq, input.nml, config.yaml inputs, exe manifest",
           "sources": {r: f"<CORIOLIS_TASMAN_ARCHIVE>/{tas[r].parent.name}/{tas[r].name}" for r in tas}
           | {"global_25km_run": f"{ctl.name}/output020"}
           | {f"access-om3-configs {b}": c for b, c in set(src.values())},
           "pairs": {}}
    for r, lab in RES:
        t = from_dir(tas[r], f"Tasman {lab}")
        g = glob25 if r == "4th" else dev[src[r][1]]
        out["pairs"][r] = {"tasman": t["label"], "global": g["label"], **compare(t, g)}
    d25 = dev[src["4th"][1]]
    out["pairs"]["dev25_vs_run"] = {"tasman": d25["label"], "global": glob25["label"], **compare(d25, glob25)}
    for r, p in out["pairs"].items():
        print(f"== {r}: {p['tasman']}  vs  {p['global']}")
        for row in (r for r in p["physics"] if r["differs"]):
            print(f"   {row['group']:9s} {row['row']:32s} {row['tasman']!s:32s} {row['global']!s:32s} {','.join(row['params'])}")
        for gname, ks in p["other"].items():
            print(f"   [{gname}] {len(ks)}: {' '.join(ks)}")
        for k, v in p["coupling"].items():
            print(f"   coupling {k}: {v[0]}  |  {v[1]}")
    for p in out["pairs"].values():
        del p["all"]                     # keep the JSON small: the groups above list every differing parameter
    path = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else OUT
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    print("wrote", path)


def val(r, v):
    return f"`{v}`" if r["row"].startswith("`") else v        # parameter values as code, the rest as text


def rows(P, pair):
    return {r["row"]: r for r in P[pair]["physics"]}


def table_all(P):
    """Rows that differ, with the same values, in all three pairs."""
    R = [rows(P, r) for r in ("4th", "10th", "20th")]
    o = ["| Setting | Tasman | Global (25 km run and 8 km) | What it does |", "|---|---|---|---|"]
    for label, _, meaning in ROWS:
        rs = [x.get(label) for x in R]
        if all(x and x["differs"] for x in rs) and len({(x["tasman"], x["global"]) for x in rs}) == 1:
            o.append(f"| {label} | {val(rs[0], rs[0]['tasman'])} | {val(rs[0], rs[0]['global'])} | {meaning} |")
    return "\n".join(o)


def table_res(P):
    """The other rows that differ in at least one pair, one column per run or configuration."""
    R = {r: rows(P, r) for r in ("4th", "10th", "20th")}
    o = ["| Setting | Tasman 1/4° | Global 25 km run | Tasman 1/10° | Tasman 1/20° | Global 8 km | What it does |",
         "|---|---|---|---|---|---|---|"]
    for label, _, meaning in ROWS:
        rs = [R[r][label] for r in R]
        if not any(x["differs"] for x in rs) or (all(x["differs"] for x in rs) and
                                                   len({(x["tasman"], x["global"]) for x in rs}) == 1):
            continue
        g4 = "same" if not rs[0]["differs"] else val(rs[0], rs[0]["global"])
        g8 = "same" if not (rs[1]["differs"] or rs[2]["differs"]) else val(rs[1], rs[1]["global"])
        o.append(f"| {label} | {val(rs[0], rs[0]['tasman'])} | {g4} | {val(rs[1], rs[1]['tasman'])} | "
                 f"{val(rs[2], rs[2]['tasman'])} | {g8} | {meaning} |")
    return "\n".join(o)


def markdown():
    """Appendix E as it appears in index.md (python setup_diff.py --markdown)."""
    P = json.load(open(OUT))["pairs"]
    n = {r: sum(len(v) for v in P[r]["other"].values()) for r in P}
    assert P["10th"]["other"] == P["20th"]["other"]
    vt, vg = P["4th"]["vgrid"]
    return f"""## Appendix E · How the Tasman runs differ from the global configurations {{ #appE }}

The Tasman runs ([§6](#sec6-tasman)) took their physics settings from the global ACCESS-OM3 configurations, but not all of them. This appendix lists every difference. When MOM6 starts it writes down every setting it has read, defaults included (`MOM_parameter_doc.all`). That list for each Tasman ENSTRO run is compared with the one for the global configuration it was matched to, and so are the vertical levels, the coupling and the forcing ([`scripts/setup_diff.py`](scripts/setup_diff.py), which writes `data/setup_diff.json`). The 1/4° runs are compared with the global 25 km run used in [§6](#sec6-25km). The 1/10° and 1/20° runs are compared with the 8 km configuration (`dev-MC_8km_jra_ryf`, at the commit their settings were copied from); no 8 km run was made for this page.

**The same.** Horizontal viscosity; the eddy parameterisation (MEKE and GM at 1/4°, neither at 1/10° and 1/20°, as in the 8 km configuration); the mixing schemes, apart from the background value below; mixing by internal tides, sunlight that reaches deeper where there is less chlorophyll, and restoring of surface salinity (all three read the global configuration's files, interpolated to the regional grid); the Coriolis settings; the time step for heating, cooling and mixing (`DT_THERM`); and the weather and rivers, the same JRA55-do repeat year (1990–91).

**Different at all three grid spacings.** The Tasman runs use an older equation of state, because the boundary data from ACCESS-OM2-01 are in its variables (potential temperature, practical salinity). They have four bug fixes on, as in the regional template they were built from; OM3 still keeps the old errors, to keep its answers unchanged. And their vertical levels, also from the template, are much coarser near the surface: both have {vt["levels"]}, but Tasman has {vt["levels_top_100m"]} in the upper 100 m and OM3 {vg["levels_top_100m"]}.

{table_all(P)}

**Different at some grid spacings.** "same" means the global value equals the Tasman one.

{table_res(P)}

The Tasman background diffusivity `KD`, 8 × 10⁻⁶ m² s⁻¹, is the value the global 25 km run uses; the configurations on the development branches (8 km and 25 km) still had 1.5 × 10⁻⁵. The 1/10° and 1/20° time steps were set when those runs were built, not copied: the tracer step of 1200 s follows tests of the global 8 km configuration, and at 1/20° both steps are halved, so that water moves only part of a grid cell in one step.

**Coupling.** The global runs have sea ice (CICE6); the Tasman runs have none, which matters little, as no sea ice forms between 48°S and 25°S. The global runs also rescale the freshwater input at each step so that over the whole ocean it adds up to zero (the regional runs, open at their edges, do not), and spread river runoff and iceberg melt over the ocean with their own maps (the regional runs use the coupler's default). The global 25 km run also carries a biogeochemistry model (WOMBATlite), which does not act back on the physics: in both, the chlorophyll that sets how deep sunlight reaches is read from a file. The global runs' executable was built from MOM6 three commits later than the Tasman one: a faster search in the vertical remapping, a fix to one diagnostic, and build changes, none meant to change the results.

**Differences that come from the domain being a region.** {n["4th"]} more settings differ at 1/4° ({n["10th"]} at 1/10° and 1/20°), either because the model covers a region, not the globe, or with no effect on the flow: the grid's size and shape (no wrap-around, no fold over the Arctic), the open boundaries and their data (`OBC_*`), the sea floor (from GEBCO, with a 10 m minimum depth and no narrowed straits), the starting state (from ACCESS-OM2-01, not the World Ocean Atlas), file names, a passive age tracer, diagnostics in density layers, the layout of restart files, and a setting that acts only in the first two hours of a run that starts from rest (every compared run starts from a restart).

??? note "Every one of those settings, by group"

{others(P)}
"""


NAMES = {"regional": "regional domain", "files": "input file names", "initial": "starting state", "passive": "passive tracers",
         "output": "diagnostics and output", "startup": "start-up only"}


def others(P):
    o = []
    for r, lab in [("4th", "1/4° against the global 25 km run"), ("10th", "1/10° (and 1/20°) against the 8 km configuration")]:
        o.append(f"    **{lab}.**")
        o.append("")
        for g in NAMES:
            if g in P[r]["other"]:
                o.append(f"    - *{NAMES[g]}*: " + ", ".join(f"`{k}`" for k in P[r]["other"][g]))
        o.append("")
    return "\n".join(o).rstrip()


if __name__ == "__main__":
    if "--markdown" in sys.argv:
        print(markdown())
    else:
        main()
