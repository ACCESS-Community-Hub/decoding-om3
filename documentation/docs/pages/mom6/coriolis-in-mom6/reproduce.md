---
title: Coriolis in MOM6 · reproducing the page
render_macros: false
---

# Reproducing *Coriolis in MOM6*

This folder holds the page and everything behind it. You can edit the text without any model output. Redrawing a model-output figure needs the runs, and those are made from the
[mom6-coriolis-configs](https://github.com/chrisb13/mom6-coriolis-configs) repository with the
[ACCESS Experiment Generator](https://github.com/ACCESS-NRI/access-experiment-generator) and payu on NCI Gadi.

## What is where

| Path | What it holds |
|---|---|
| `index.md` | the page text (Markdown) |
| `../../../assets/coriolis-in-mom6/NN_*.html` | the figures, frozen: inline SVG and, for the animations, the script that drives them. The page includes them with `--8<--` lines |
| `../../../assets/coriolis-in-mom6/style.html` | the page's own styles (figure colours, badges, tables), included at the top of `index.md` |
| `scripts/` | checks, analysis and figure-drawing code (one flat folder, so imports work) |
| `scripts/paths.py` | the one place that says where model output is found |
| `data/` | the small files the §6 figures are drawn from, and recorded check results |
| `lean/Coriolis.lean` | the machine-checked proofs (check 1) |

## Editing the text

Edit `index.md` and preview the site locally:

```bash
cd documentation
python -m venv .venv && .venv/bin/pip install -r requirements.txt
READTHEDOCS_CANONICAL_URL=http://localhost/ .venv/bin/mkdocs serve
```

Leave the `--8<--` include lines alone unless you are moving a figure. Each badge (for example `✔ 3 · pinned source`) is a link to its entry in Appendix D, near the end of the page. That entry says how the claim was checked. If you change a claim, update its entry too.

## The model runs

Each model-output figure comes from one sweep in mom6-coriolis-configs (`experiment-generator/*.yaml`). The sweep is run with
`experiment-generator/pbs/gen_and_run.pbs`. The configs repository's README explains how to run a sweep (set `test_path`, then `qsub`) and where payu puts the output.

| Page | Figure(s) | Sweep (configs repo) | Runs read (payu archive names) | Analysis → data | Drawn by |
|---|---|---|---|---|---|
| §3 tiny ocean | 03, 04, 05, 07 | `toy_all.yaml` (1 step, `NRUNS=1`) | `coriolis_toy9-toy-<scheme>-*` | `check_toy.py` (check 2b, prints and `--json`) | `toy_anim.py`, `toy_section.py`, `real.py` (`toy_panels`), `figures.py` |
| §3 tiny ocean, clamp on | (text in §3) | none: copies of the toy runs with `BOUND_CORIOLIS = True` added to `MOM_override`, run the same way | one folder per scheme, each with `toy.nc` | `clamp_toy.py <clamp runs> --json ../data/clamp_toy.json` | – |
| §4 gyre | 09 | `gyre_schemes.yaml`; Munk checks `gyre_nodrag.yaml`, `gyre_munk.yaml` | `coriolis_gyre3-gyre-*`, `coriolis_gyre_nodrag-*`, `coriolis_gyre_munk-*` | `munk_check.py` (where the boundary current reverses, quoted in §4) | `real.py` (`gyre`) |
| §5 jet | 13, 14, 15 | `jet.yaml` | `coriolis_jet-jet{A,B,S}-*` | read directly | `real.py` (`jet`, `ee`, `split`) |
| §5 jet version C (thin layer) | 14 | none: copies of the six `coriolis_jet-jetA-*` runs, and of `coriolis_jet-jetS-om3like` and `coriolis_jet-jetS-enstro`, with `TOPO_CONFIG = "Phillips"`, `PHILLIPS_HTOP = 600` set in `MOM_input`, run the same way; `enstro-clamp` is the jetA ENSTRO copy with `BOUND_CORIOLIS = True` | one folder (`CORIOLIS_JET_C`) with subfolders `energy` … `robust`, `om3like`, `enstro-split`, `enstro-clamp` | `jet_c.py --om3-ic <CORIOLIS_TASMAN_ARCHIVE>/tasman_ryf_4th/output000/MOM_IC.nc --json ../data/jet_c.json` | `real.py` (`ee`) |
| §5 jet, fast solver with β or a ridge | (text in §5) | none: copies of four `coriolis_jet-jetS-*` runs (ENERGY, ENSTRO, ENSTRO with `SADOURNY = False`, OM3-like) with `BETA = 1.6E-11`, `BETA_LAT_REF = 320`, or `TOPO_CONFIG = "Phillips"`, `PHILLIPS_HTOP = 375`, set in `MOM_input`, run the same way | two folders, each with subfolders `energy`, `enstro`, `enstro-sadourny-flip`, `om3like` | `jet_fastsolver.py <β runs> <ridge runs> --json ../data/jet_fastsolver.json` | – |
| §5 jet, nudged copies | (text in §5) | none: the `jet{A,B}-enstro` inputs, run to day 1 with `DAYMAX = 1`; then restarted from it (`input_filename = 'r'`, restart files in `INPUT/`) to day 400 unchanged (`<V>-c0`) and nudged by `jet_perturb_u.py <restart> <out> <seed>` (`<V>-r1`, `<V>-r2`, seeds 1, 2); `<V>-n1`, `<V>-n2` start from day 0 with `VELOCITY_IC_PERTURB_AMP = 0.01000001` and `0.00999999` | one folder with subfolders `A-c0` … `B-n2` | `jet_noise.py <folder> --json ../data/jet_noise.json` | – |
| §6 Tasman Sea 1/4°, 1/10°, 1/20° | 18, 19 | `tasman_ryf_<res>.yaml` after the spin-up and noise restarts described in `experiment-generator/README-tasman.md` (config branches `tasman-ryf-<res>`) | `tasman_ryf_<res>-{enstro,energy,noise1,noise2}`, and at 1/4° also `tasman_ryf_4th-{lamb81,weno5}` | `tasman_compare.py` → `data/tasman/<res>.json` | `tasman.py` |
| §6 global ACCESS-OM3 25 km | 20, 22, 23 | `om3_25km_ryf.yaml` after the noise restarts and one-month check described in its header (config branch `om3-25km-ryf`) | `om3_25km_ryf-{energy,noise1,noise2}`; ENSTRO is the original run `MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028` (`/g/data/ik11/outputs/access-om3-025`), `output020`–`024` | `om3_25km_compare.py` → `data/om3_25km.json`; `om3_25km_meke.py` → `data/om3_25km_meke.json`; `om3_25km_regional.py` → `data/om3_25km_regional.json`, `data/om3_25km_regional_map.json`; `om3_25km_ssh_obs.py` (also reads CMEMS daily altimetry, `SEALEVEL_GLO_PHY_L4_MY_008_047`, in `/g/data/av17/access-nri/OM3/CMEMS`) → `data/om3_25km_ssh_obs.json`, `data/om3_25km_ssh_obs_map.json` | `om3_25km.py` |
| Appendix E, Tasman settings against the global ones | (two tables) | none: reads the Tasman ENSTRO runs and the global 25 km run above, and the two access-om3-configs commits the Tasman physics was copied from (`dev-MC_25km_jra_ryf` f05e442, `dev-MC_8km_jra_ryf` b1e78f0; named in each Tasman run's `MOM_override`) | `tasman_ryf_<res>-enstro/output000`; `MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028/output020` | `setup_diff.py` → `data/setup_diff.json` | `setup_diff.py --markdown` |
| §6 ANU-TUB 0.25° | 17 | `anu_tub_spinup.yaml` (5 years), then `perturb_restart.py`, then `anu_tub_branches.yaml` (3 years each) | `tub-enstro`, `tub-energy`, `tub-enstro-pert` | `tub_compare.py` → `data/tub_compare.json`; `tub_bands_by_year.py` → `data/tub025.json` | `tub025.py` |

Figures 02, 06 and 08, 11, 12 need no model output. Figure 02 is an analytical calculation (`mockups.py`) and figure 06 is the corner diagram (`corner.py`). Figures 08, 11 and 12 are mock-ups (`mockups.py`) that the page no longer shows; nor does it show figure 10, the force balance across the gyre's boundary current (`real.py`, `vort`). Figure 01 is the C-grid diagram (`figures.py`), and figure 21 the water column and grid corners behind the enstrophy formula in §2 (`column.py`).

The MOM6-only cases (toy, gyre, jet) use `mom6-solo` from `access-om3/2026.05.004` (MOM6 `d11a149`) on the `normalsr` queue.
The ANU-TUB sweeps start from the upstream configuration at a fixed commit and change only the Coriolis
settings, plus the run bookkeeping.

### Pointing the scripts at the runs

```bash
export CORIOLIS_ARCHIVE=/scratch/$PROJECT/$USER/mom6/archive   # payu's default; set this if you used another laboratory
export CORIOLIS_TOY_INPUT=/scratch/$PROJECT/$USER/mom6/input/coriolis-toy   # h_ic.nc, topog.nc from the toy branch's input/make_inputs.py
export CORIOLIS_JET_C=/scratch/$PROJECT/$USER/mom6/jet-c   # jet version C, made by hand (table above); this is the default
export HDF5_USE_FILE_LOCKING=FALSE
cd scripts
python tub_compare.py          # writes ../data/tub_compare.json (if the ANU-TUB runs are in another laboratory, set CORIOLIS_ARCHIVE to it for these two)
python tub_bands_by_year.py    # writes ../data/tub025.json
export CORIOLIS_TASMAN_ARCHIVE=/scratch/$PROJECT/$USER/access-om3/archive   # where the Tasman runs are (payu's default for ACCESS-OM3)
python tasman_compare.py       # writes ../data/tasman/{4th,10th,20th}.json; streams daily surface fields (1/20°: ~30 min)
python tasman_compare.py --stats-only   # quicker: refreshes only the ocean.stats.nc numbers (kinetic energy by year and depth band, kestats.py)
python tasman.py --markdown    # prints the §6 Tasman subsection with its numbers filled in from data/tasman (paste over the one in index.md)
export CORIOLIS_25KM_ARCHIVE=/scratch/$PROJECT/$USER/access-om3/archive    # where the 25 km branches are (defaults to CORIOLIS_TASMAN_ARCHIVE)
export CORIOLIS_25KM_CONTROL=/g/data/ik11/outputs/access-om3-025/MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028   # the default
python om3_25km_compare.py    # writes ../data/om3_25km.json; reads ~2.5 GB of daily surface speed per run and year (~40 min in all)
python om3_25km_compare.py --stats-only  # the same for the 25 km runs
python om3_25km_regional.py maps /scratch/$PROJECT/$USER/maps25 --procs 3   # annual maps per run and year (~120 GB read, ~0.2 GB written)
python om3_25km_regional.py stats /scratch/$PROJECT/$USER/maps25           # writes ../data/om3_25km_regional.json (regional numbers in the 25 km text) and ../data/om3_25km_regional_map.json (figure 22)
python om3_25km_ssh_obs.py obs /scratch/$PROJECT/$USER/sshobs     # observed sea-level std on 1° from CMEMS daily files, 2019-2023 (~10 GB read)
python om3_25km_ssh_obs.py model /scratch/$PROJECT/$USER/sshobs   # the same for each run, from monthly zos and zossq, 1920-1924
python om3_25km_ssh_obs.py stats /scratch/$PROJECT/$USER/sshobs   # writes ../data/om3_25km_ssh_obs.json and ../data/om3_25km_ssh_obs_map.json (figure 23, sea level against satellites)
python om3_25km_meke.py --json ../data/om3_25km_meke.json   # the eddy parameterisation's viscosity MEKE_KU by region (one sentence in the 25 km text)
python om3_25km.py --markdown  # prints the §6 25 km subsection with its numbers filled in (paste over the one in index.md)
export CORIOLIS_OM3_CONFIGS=$PWD/access-om3-configs   # a clone of ACCESS-NRI/access-om3-configs with dev-MC_25km_jra_ryf and dev-MC_8km_jra_ryf fetched
python setup_diff.py           # writes ../data/setup_diff.json: every MOM6 setting, the vertical levels and the coupling, Tasman against global
python setup_diff.py --markdown  # prints Appendix E from it (paste over the one in index.md)
python redraw.py --out ../redrawn          # redraws every figure and compares it with the published copy
```

The ANU-TUB and Tasman runs set payu's `experiment:` name, so their archive folders have no hash suffix. The
Experiment Generator runs (toy, gyre, jet) are found as `<repository_directory>-<branch>-<hash>`.

On NCI the analysis was run with the `analysis3` environment (`/g/data/xp65`), which has `netCDF4`, `xarray`,
`matplotlib` and `contourpy`.

### Redrawing a figure

`scripts/redraw.py [FIGURE_ID ...]` calls the code that drew each figure and writes the result to `--out`. Then it compares
that with the published file in `assets/coriolis-in-mom6/`, byte for byte. When this folder was set up, all 17 figures then on the page (figure 16, the 100 km runs, has since been removed)
redrew identically from the runs, and the analysis scripts above rewrote every file in `data/` identically.

To change a figure, edit its drawing script, redraw it, check the result, and copy the redrawn file over the published one.
A caption can also be edited directly in the published file, but then `redraw.py` will report the difference until the
script is changed to match.

## The checks that need no model run

```bash
cd scripts
lean ../lean/Coriolis.lean                  # check 1: every theorem accepted, no sorry
python fsrc.py /path/to/MOM6                # check 2a: the Fortran statements, rewritten mechanically and run
python schemes_check.py                     # check 2a: conservation tests; rewrites ../data/schemes.json
python check_pins.py /path/to/MOM6          # check 3: fails if any quoted line range changed
python check_toy.py [--json out.json]      # check 2b: hand formulas against the compiled model (needs the toy runs,
                                           # and for ROBUST_ENSTRO the toy's h_ic.nc through CORIOLIS_TOY_INPUT)
```

`/path/to/MOM6` is a checkout of [ACCESS-NRI/MOM6](https://github.com/ACCESS-NRI/MOM6) at `d11a149`, the commit
in the `access-om3/2026.05.004` release. `check_toy.py` finds the toy runs through `paths.py`, like the figure scripts.

## Still to come

- The links to mom6-coriolis-configs point at branch names. They will be pinned to commits once that repository's history is final.
