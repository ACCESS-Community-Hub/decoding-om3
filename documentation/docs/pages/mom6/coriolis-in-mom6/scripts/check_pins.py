"""Change alarm (principle 3). Fails if any quoted MOM6 line range no longer
matches the hash recorded when the page was written.
Usage: check_pins.py <path-to-MOM6-checkout> [--record]"""
import hashlib, json, subprocess, sys, pathlib
root = pathlib.Path(sys.argv[1]); pins_file = pathlib.Path(__file__).resolve().parent.parent / "data/pins.json"
pins = json.loads(pins_file.read_text())
def digest(p):
    lines = (root/p["file"]).read_text().splitlines()[p["start"]-1:p["end"]]
    return hashlib.sha256("\n".join(l.rstrip() for l in lines).encode()).hexdigest()
if "--record" in sys.argv:
    pins["commit"] = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    for p in pins["pins"]: p["sha256"] = digest(p)
    pins_file.write_text(json.dumps(pins, indent=1)); print("recorded", len(pins["pins"]), "pins at", pins["commit"][:7]); sys.exit(0)
bad = [p for p in pins["pins"] if digest(p) != p["sha256"]]
for p in pins["pins"]:
    print(("CHANGED " if p in bad else "ok      ") + f'{p["file"]}:{p["start"]}-{p["end"]}  {p["what"]}')
sys.exit(1 if bad else 0)
