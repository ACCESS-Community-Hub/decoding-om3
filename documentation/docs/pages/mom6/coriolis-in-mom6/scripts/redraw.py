"""Redraw the page's figures from the scripts and compare them with the published copies.

The page includes frozen figure files from docs/assets/coriolis-in-mom6/ (see ../reproduce.md). This script calls the
drawing code that made each one, writes the result to an output folder, and says whether it matches the published
file. Model-output figures need the runs (scripts/paths.py says where they are looked for); the others need nothing.

  python redraw.py [--out DIR] [FIGURE_ID ...]       (default: all figures, output to ./redrawn)

"identical" means byte for byte. Otherwise the number of differing stretches is printed with the first few. Some
published captions were edited after drawing (cross-reference links, a wrapper <div>), so a handful of small
differences in captions is expected; the drawing itself should match.
"""
import argparse, difflib, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PUBLISHED = HERE.parents[3] / "assets/coriolis-in-mom6"
BLOCK = re.compile(r'<div class="(fig(?: [^"]*)?|figt|casc|panels)"')


def _block_end(h, i):
    depth, j, tok = 0, i, re.compile(r"<(/?)(div|script|style)\b")
    while True:
        m = tok.search(h, j)
        if m.group(2) in ("script", "style") and not m.group(1):
            j = h.index(f"</{m.group(2)}>", m.start()) + len(m.group(2)) + 3; continue
        j = m.end()
        if m.group(2) == "div":
            depth += -1 if m.group(1) else 1
            if depth == 0:
                return h.index(">", m.start()) + 1


def blocks(h):
    """Top-level figure blocks in an HTML string, each with the <script> that directly follows it."""
    out, i = [], 0
    while (m := BLOCK.search(h, i)):
        e = _block_end(h, m.start())
        s = re.match(r"\s*<script\b", h[e:])
        if s:
            e = h.index("</script>", e) + 9
        out.append(h[m.start():e]); i = e
    return out


def _toy_h0():
    import netCDF4, numpy as np, paths
    with netCDF4.Dataset(paths.TOY_INPUT / "h_ic.nc") as nc:
        return np.array(nc["h"][0], dtype=float)


def _box(key, n=0):
    import mockups
    return lambda: blocks(mockups.box(key))[n]


def _first(fn):
    return lambda: blocks(fn())[0]


def _figt(fn):
    return lambda: f'<div class="figt">{fn()}</div>'


def _panels():
    import toy_section, figures
    return [b for b in blocks(toy_section.schemes_block(lambda *a: "", figures)) if b.startswith('<div class="panels"')][0]


FIGS = {  # published id -> function returning that figure's HTML
    "01_sec1_figt": _figt(lambda: __import__("figures").cgrid()),
    "02_sec2_analytical-calculation": _box("Schematic (Manim or TikZ)"),
    "03_sec3_worked-example-the-two-orders": lambda: blocks(__import__("toy_anim").anim(_toy_h0()))[0],
    "04_sec3_starting-state-read-from-the-m": lambda: blocks(__import__("toy_section").start_box(_toy_h0()))[0],
    "05_sec3_model-output-every-toy-run": _first(lambda: __import__("real").toy_panels()),
    "06_sec3_figt": _figt(lambda: __import__("corner").svg()),
    "07_sec3_panels": _panels,
    "08_sec3_mock-up-synthetic-numbers-layo": _box("Same style of panel for <code>ROBUST_ENSTRO</code> and the WENO schemes. These are not simple weighted averages (they pick values depending on flow direction and layer thickness), so they need a different kind of diagram and a model run to illustrate."),
    "09_sec4_model-output-mom6-release-buil": _box("Three maps of the circulation", 0),
    "10_sec4_model-output-mom6-release-buil": _box("Three maps of the circulation", 1),
    "11_sec4_mock-up-synthetic-numbers-layo": _box("Sea-level change from the initial state against time, one line per scheme."),
    "12_sec4_mock-up-synthetic-numbers-layo": _box("Time–longitude plot of the wave with the predicted slope drawn on top; table of speed error per scheme."),
    "13_sec5_model-output-mom6-release-buil": _box("Animation (Manim, from model output)"),
    "14_sec5_model-output-mom6-release-buil": _box("Energy and enstrophy against time"),
    "15_sec5_model-output-mom6-release-buil": _box("Two small panels"),
    "17_sec6_model-output-anu-tub-0-25-gadi": _first(lambda: __import__("tub025").section()),
    "18_sec6_model-output-tasman-ke-by-res": lambda: blocks(__import__("tasman").section())[0],
    "19_sec6_model-output-tasman-divergence": lambda: blocks(__import__("tasman").section())[1],
    "20_sec6_model-output-om3-25km-global": _first(lambda: __import__("om3_25km").section()),
    "21_sec2_figt": _figt(lambda: __import__("column").svg()),
    "22_sec6_model-output-om3-25km-regional": lambda: __import__("om3_25km").regional_section(),
    "23_sec6_model-output-om3-25km-ssh-obs": lambda: __import__("om3_25km").ssh_section(),
}


DARK = '[data-md-color-scheme="custom-dark"]'
OLD_DARK = ':root[data-theme="dark"]'


def _rules(css):
    out, i = [], 0
    while (j := css.find("{", i)) >= 0:
        depth, k = 1, j + 1
        while depth and k < len(css):
            depth += {"{": 1, "}": -1}.get(css[k], 0); k += 1
        out.append((css[i:j].strip(), css[j + 1:k - 1])); i = k
    return out


REM = re.compile(r"(?<![\w.-])(\d*\.?\d+)rem\b")


def _rem(m):
    """Material's root font is 20px or more, not 16px: rem sizes follow the site's body text instead (--r, style.html)."""
    return f"calc({m.group(1)}*var(--r))"


def material(h):
    """Same rewrite as the published copies: dark mode follows the site's toggle (body[data-md-color-scheme]) instead
    of the stand-alone page's prefers-color-scheme / :root[data-theme]; rem -> calc(x*var(--r)); links to the old notes become relative."""
    def css(c):
        keep = []
        for pre, body in _rules(c):
            if pre.startswith("@media") and "prefers-color-scheme" in pre and "data-theme" in body:
                continue
            if pre.startswith("@media"):
                keep.append(pre + "{" + "".join(f"{p.replace(OLD_DARK, DARK)}{{{b}}}" for p, b in _rules(body)) + "}")
            else:
                keep.append(f"{pre.replace(OLD_DARK, DARK)}{{{body}}}")
        return "\n".join(keep)
    h = re.sub(r"<style>(.*?)</style>", lambda m: "<style>\n" + REM.sub(_rem, css(m.group(1))) + "\n</style>", h, flags=re.S)
    return h.replace("https://decoding-access-om3.readthedocs.io/mom6/coriolis-term/", "../coriolis-term/")


def compare(old, new):
    """Differing stretches, compared tag by tag (fast on the large figures); returned as character ranges."""
    if old == new:
        return []
    tok = lambda h: re.findall(r"[^>]*>|[^>]+$", h)
    a, b = tok(old), tok(new)
    pa = [0]; [pa.append(pa[-1] + len(t)) for t in a]
    pb = [0]; [pb.append(pb[-1] + len(t)) for t in b]
    return [(t, pa[i1], pa[i2], pb[j1], pb[j2]) for t, i1, i2, j1, j2 in
            difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if t != "equal"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="redrawn")
    ap.add_argument("ids", nargs="*")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for fid in a.ids or FIGS:
        try:
            new = material(FIGS[fid]())
        except Exception as e:
            print(f"{fid:42s} FAILED: {e!r}"); continue
        (out / f"{fid}.html").write_text(new)
        pub = PUBLISHED / f"{fid}.html"
        if not pub.exists():
            print(f"{fid:42s} drawn (no published copy to compare)"); continue
        old = pub.read_text()
        ops = compare(old, new)
        print(f"{fid:42s} " + ("identical" if not ops else f"{len(ops)} differing stretch(es)"))
        for t, i1, i2, j1, j2 in ops[:3]:
            print(f"      published {old[max(i1 - 30, 0):i2 + 10]!r}\n      redrawn   {new[max(j1 - 30, 0):j2 + 10]!r}")


if __name__ == "__main__":
    main()
