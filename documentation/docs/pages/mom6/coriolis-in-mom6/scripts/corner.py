"""Corner-cancellation diagram (Chris, 13 Nov): why multiply-then-average does no net work, corner by corner.
One PV corner q with the two u-points above/below it and the two v-points left/right of it. Theme classes from figures.CSS."""


def _arrow(x1, y1, x2, y2, cls):
    import math
    a = math.atan2(y2 - y1, x2 - x1); h = 9
    p = (f"{x2},{y2} {x2 - h*math.cos(a-0.45):.1f},{y2 - h*math.sin(a-0.45):.1f} "
         f"{x2 - h*math.cos(a+0.45):.1f},{y2 - h*math.sin(a+0.45):.1f}")
    return f'<line class="{cls}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/><polygon class="{cls}f" points="{p}"/>'


def panel(x0, title, lines, energy):
    c = 64; cx, cy = x0 + 110, 120
    o = [f'<text class="tm" x="{x0+10}" y="24" style="font-weight:700">{title}</text>',
         f'<rect class="cell" x="{cx-c}" y="{cy-c}" width="{2*c}" height="{2*c}"/>',
         f'<line class="cell" x1="{cx}" y1="{cy-c}" x2="{cx}" y2="{cy+c}"/><line class="cell" x1="{cx-c}" y1="{cy}" x2="{cx+c}" y2="{cy}"/>']
    for dy, lab in ((-c / 2, "uA"), (c / 2, "uB")):
        o.append(_arrow(cx - 14, cy + dy, cx + 14, cy + dy, "cu"))
        o.append(f'<text class="tu" x="{cx+20}" y="{cy+dy+5}">{lab}</text>')
    for dx, lab in ((-c / 2, "vL"), (c / 2, "vR")):
        o.append(_arrow(cx + dx, cy + 14, cx + dx, cy - 14, "cv"))
        o.append(f'<text class="tv" x="{cx+dx+(-10 if dx < 0 else 10)}" y="{cy+5}" text-anchor="{'end' if dx < 0 else 'start'}">{lab}</text>')
    o.append(f'<circle class="qd" cx="{cx}" cy="{cy}" r="9"/><text class="tq" x="{cx-14}" y="{cy-12}" text-anchor="end">q</text>')
    if not energy:
        for dx, dy in ((0, -c), (0, c), (-c, 0), (c, 0)):
            o.append(f'<circle class="qe" cx="{cx+dx}" cy="{cy+dy}" r="5"/>')
    for k, t in enumerate(lines):
        o.append(f'<text class="tm" x="{x0+10}" y="{cy+c+30+k*19}" style="font-size:13px">{t}</text>')
    return "".join(o)


def svg():
    from figures import _arrow_defs  # noqa: F401  (classes come from figures.CSS)
    e = panel(0, "Multiply, then average (ENERGY)", [
        "work via u:  + ¼ q (uA + uB)(vL + vR)",
        "work via v:  − ¼ q (vL + vR)(uA + uB)",
        "same q, same sums: they cancel exactly"], True)
    s = panel(340, "Average, then multiply (ENSTRO)", [
        "uA, uB each see q averaged with a",
        "different neighbour; so do vL, vR.",
        "The terms cancel only if q is uniform"], False)
    return ('<svg viewBox="0 0 680 290" class="figsvg2" style="font:600 14px system-ui,sans-serif" role="img" '
            'aria-label="One corner q with two u-points and two v-points. With multiply-then-average, its contribution to the work '
            'from the u-equation is exactly minus its contribution from the v-equation; with average-then-multiply the q values differ '
            'and the terms cancel only when q is uniform.">' + e + s + "</svg>")
