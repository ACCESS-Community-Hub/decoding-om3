"""Where the scripts find things. One place to change.

ARCHIVE  payu archive with the runs made from the mom6-coriolis-configs sweeps (see ../reproduce.md).
         Set CORIOLIS_ARCHIVE, or it defaults to payu's default laboratory, /scratch/$PROJECT/$USER/mom6/archive.
TOY_INPUT  the toy's input folder (h_ic.nc, topog.nc), made by input/make_inputs.py on the toy-8x8 branch.
         Set CORIOLIS_TOY_INPUT, or it defaults to <laboratory>/input/coriolis-toy.
TASMAN_ARCHIVE  payu archive with the Tasman Sea RYF runs (experiment-generator/README-tasman.md in the configs repo).
         Set CORIOLIS_TASMAN_ARCHIVE, or it defaults to payu's default laboratory for ACCESS-OM3,
         /scratch/$PROJECT/$USER/access-om3/archive.
JET_C    jet version C (the jet A inputs over a ridge that pokes through the interface; made by hand, see ../reproduce.md),
         one subfolder per scheme. Set CORIOLIS_JET_C, or it defaults to <laboratory>/jet-c.
OM3_CONFIGS  a clone of github.com/ACCESS-NRI/access-om3-configs (branches dev-MC_25km_jra_ryf, dev-MC_8km_jra_ryf fetched),
         read by setup_diff.py. Set CORIOLIS_OM3_CONFIGS, or it defaults to ./access-om3-configs.
DATA     ../data, the small files the page's figures are drawn from.
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
ARCHIVE = Path(os.environ.get("CORIOLIS_ARCHIVE") or
               f"/scratch/{os.environ.get('PROJECT', 'PROJECT')}/{os.environ.get('USER', 'USER')}/mom6/archive")
TASMAN_ARCHIVE = Path(os.environ.get("CORIOLIS_TASMAN_ARCHIVE") or
                      f"/scratch/{os.environ.get('PROJECT', 'PROJECT')}/{os.environ.get('USER', 'USER')}/access-om3/archive")
TOY_INPUT = Path(os.environ.get("CORIOLIS_TOY_INPUT") or ARCHIVE.parent / "input/coriolis-toy")
JET_C = Path(os.environ.get("CORIOLIS_JET_C") or ARCHIVE.parent / "jet-c")
# Global 25 km branches (experiment-generator/om3_25km_ryf.yaml in the configs repo): om3_25km_ryf-{energy,noise1,noise2}.
OM3_25KM_ARCHIVE = Path(os.environ.get("CORIOLIS_25KM_ARCHIVE") or TASMAN_ARCHIVE)
# Their ENSTRO control is the original run they branch from (1 Jan 1920 = its restart019): years 1920-1924 = output020-024.
OM3_25KM_CONTROL = Path(os.environ.get("CORIOLIS_25KM_CONTROL") or
                        "/g/data/ik11/outputs/access-om3-025/MC_25km_jra_ryf+wombatlite-test5.1-5c6ad028")
OM3_CONFIGS = Path(os.environ.get("CORIOLIS_OM3_CONFIGS") or "access-om3-configs")

# toy sweep (experiment-generator/toy_all.yaml): CORIOLIS_SCHEME value -> branch name
TOY = {"SADOURNY75_ENERGY": "toy-energy", "SADOURNY75_ENSTRO": "toy-enstro", "ARAKAWA_HSU90": "toy-ah90",
       "ARAKAWA_LAMB81": "toy-al81", "ARAKAWA_LAMB_BLEND": "toy-alblend", "ROBUST_ENSTRO": "toy-robust",
       "WENOVI3RD_PV_ENSTRO": "toy-weno3", "WENOVI5TH_PV_ENSTRO": "toy-weno5", "WENOVI7TH_PV_ENSTRO": "toy-weno7"}


def run(repo, branch, segment="output000"):
    """Output folder of one Experiment Generator branch: <ARCHIVE>/<repo>-<branch>-<uuid>/<segment>."""
    hits = sorted(ARCHIVE.glob(f"{repo}-{branch}-[0-9a-f]*/{segment}"))
    return hits[0] if hits else ARCHIVE / f"{repo}-{branch}-MISSING" / segment


def toy(scheme):
    """Output folder of the toy run for one CORIOLIS_SCHEME value."""
    return run("coriolis_toy9", TOY[scheme])
