"""§2 diagram for the enstrophy formula: (a) one water column, its thickness h, area ΔA and spin f + ζ, so q = (f + ζ)/h and
its share of Z is ½ q² h ΔA; (b) on the grid, q sits at cell corners and Z adds one such share per corner.

Theme-aware inline SVG (colours from the page's style.html classes and variables). Published as
assets/coriolis-in-mom6/21_sec2_figt.html (see redraw.py).
"""

FONT = "font:600 14px system-ui,sans-serif"
IT = "font-style:italic"


def _t(x, y, s, cls="tm", anchor="start", style=""):
    st = f' style="{style}"' if style else ""
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}"{st}>{s}</text>'


def column():
    cx, top, bot, rx, ry = 150, 74, 190, 58, 15
    out = [_t(10, 24, "(a) one water column", style="font-weight:700")]
    # body (light fill), back of the bottom rim dashed, front rim and sides solid
    out.append(f'<path d="M{cx - rx},{top} L{cx - rx},{bot} A{rx},{ry} 0 0 0 {cx + rx},{bot} L{cx + rx},{top} Z" '
               f'style="fill:var(--line);stroke:none"/>')
    out.append(f'<path d="M{cx - rx},{bot} A{rx},{ry} 0 0 1 {cx + rx},{bot}" style="fill:none;stroke:var(--mut);stroke-width:1.2;stroke-dasharray:4 4"/>')
    out.append(f'<path d="M{cx - rx},{bot} A{rx},{ry} 0 0 0 {cx + rx},{bot}" style="fill:none;stroke:var(--fg);stroke-width:1.4"/>')
    out.append(f'<line x1="{cx - rx}" y1="{top}" x2="{cx - rx}" y2="{bot}" style="stroke:var(--fg);stroke-width:1.4"/>')
    out.append(f'<line x1="{cx + rx}" y1="{top}" x2="{cx + rx}" y2="{bot}" style="stroke:var(--fg);stroke-width:1.4"/>')
    out.append(f'<ellipse cx="{cx}" cy="{top}" rx="{rx}" ry="{ry}" style="fill:var(--card);stroke:var(--fg);stroke-width:1.4"/>')
    out.append(_t(cx, top + 5, "area ΔA", anchor="middle", style="font-size:13px"))
    # spin: an arc round the front of the column, arrowhead at its right end
    my = 136
    out.append(f'<path d="M{cx - rx - 8},{my} A{rx + 8},{ry + 5} 0 0 0 {cx + rx + 8},{my}" style="fill:none;stroke:var(--acc);stroke-width:2.5"/>')
    ax, ay = cx + rx + 8, my
    out.append(f'<polygon points="{ax},{ay - 9} {ax - 6},{ay + 3} {ax + 6},{ay + 3}" style="fill:var(--acc)"/>')
    out.append(_t(40, my - 4, "spin", anchor="middle", style="fill:var(--acc)"))
    out.append(_t(40, my + 14, "f + ζ", anchor="middle", style=f"fill:var(--acc);{IT}"))
    # thickness
    hx = cx + rx + 34
    out.append(f'<line x1="{hx}" y1="{top + 2}" x2="{hx}" y2="{bot - 2}" style="stroke:var(--mut);stroke-width:1.2"/>')
    for y, d in ((top, 1), (bot, -1)):
        out.append(f'<polygon points="{hx},{y} {hx - 4},{y + 8 * d} {hx + 4},{y + 8 * d}" style="fill:var(--mut)"/>')
    out.append(_t(hx + 10, (top + bot) / 2 + 5, "h", style=IT))
    out.append(_t(hx + 10, (top + bot) / 2 + 22, "thickness", style="font-size:12px;font-weight:500"))
    # what the picture says
    out.append(_t(10, 236, '<tspan class="tq" style="font-style:italic">q</tspan> = (<tspan style="font-style:italic">f</tspan> + ζ) / <tspan style="font-style:italic">h</tspan>: spin per metre of thickness'))
    out.append(_t(10, 257, 'water in the column: <tspan style="font-style:italic">h</tspan> ΔA'))
    out.append(_t(10, 278, 'its share of <tspan style="font-style:italic">Z</tspan>: ½ <tspan class="tq" style="font-style:italic">q</tspan>² × <tspan style="font-style:italic">h</tspan> ΔA'))
    return out


def grid():
    x0, y0, d, n = 430, 46, 58, 3
    out = [_t(370, 24, "(b) add up over the corners", style="font-weight:700")]
    for i in range(n + 1):
        out.append(f'<line class="cell" x1="{x0 + i * d}" y1="{y0}" x2="{x0 + i * d}" y2="{y0 + n * d}"/>')
        out.append(f'<line class="cell" x1="{x0}" y1="{y0 + i * d}" x2="{x0 + n * d}" y2="{y0 + i * d}"/>')
    hx, hy = x0 + d, y0 + d  # the corner picked out
    out.append(f'<rect class="grp" x="{hx - d / 2}" y="{hy - d / 2}" width="{d}" height="{d}"/>')
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = x0 + i * d, y0 + j * d
            out.append(f'<circle class="qd" cx="{x}" cy="{y}" r="{8 if (x, y) == (hx, hy) else 5}"/>')
    out.append(_t(hx - 12, hy - 12, "q", cls="tq", anchor="end", style=IT))
    out.append(_t(hx + 4, hy + d / 2 - 7, "ΔA", style="font-size:13px"))
    out.append(_t(370, 257, '<tspan style="font-style:italic">Z</tspan> = ½ Σ <tspan style="font-style:italic">h</tspan> <tspan class="tq" style="font-style:italic">q</tspan>² ΔA, over every corner'))
    out.append(_t(370, 278, "(h here is the thickness at the corner)", style="font-size:12px;font-weight:500"))
    return out


def svg():
    label = ("A water column of thickness h and area ΔA spins at f + ζ; its potential vorticity q is that spin divided by h, "
             "and its share of the enstrophy Z is half q squared times its volume h ΔA. On the grid q sits at the cell "
             "corners, and Z adds one such share per corner.")
    body = "".join(column() + grid())
    return (f'<svg viewBox="0 0 680 292" class="figsvg2" style="{FONT}" role="img" aria-label="{label}">{body}</svg>')


if __name__ == "__main__":
    print(f'<div class="figt">{svg()}</div>')
