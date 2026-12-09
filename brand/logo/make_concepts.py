"""Generates the three CareBridge logo concepts (black, 256 canvas) + lockups. Run: python make_concepts.py"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "concepts")
os.makedirs(OUT, exist_ok=True)
INK = "#000"
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 256" width="{w}" height="256">'


def save(name, body, w=256):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(HEAD.format(w=w) + body + "</svg>\n")


def lens(p0, p1, r):
    """Leaf: two equal circular arcs between p0 and p1."""
    (x0, y0), (x1, y1) = p0, p1
    return (f"M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f} "
            f"A{r} {r} 0 0 1 {x0:.1f} {y0:.1f}Z")


def band(cx, cy, ro, ri):
    """Half-ring (arch) standing on y = cy."""
    return (f"M{cx - ro} {cy} A{ro} {ro} 0 0 1 {cx + ro} {cy} L{cx + ri} {cy} "
            f"A{ri} {ri} 0 0 0 {cx - ri} {cy}Z")


# A: Sprout Bridge. A bridge arch; a two-leaf sprout grows from its crown (recovery growing out of the crossing).
A_CY = 218
a_sym = (f'<path fill="{INK}" d="{band(128, A_CY, 104, 76)}"/>'
         f'<rect fill="{INK}" x="120" y="88" width="16" height="40" rx="2"/>'
         f'<path fill="{INK}" d="{lens((124, 94), (60, 40), 44)} {lens((196, 40), (132, 94), 44)}"/>')
save("a-symbol.svg", a_sym)

# B: Kolam Cross. One closed line with four petals around a 1-4 dot grid, the doorstep kolam drawn every morning.
cx, cy = 128, 128
pts = []
for i in range(721):
    t = math.radians(i / 2)
    r = 66 + 40 * math.cos(4 * t)   # petals on the axes: the kolam is also a care cross
    pts.append(f"{cx + r * math.cos(t):.1f} {cy - r * math.sin(t):.1f}")
dot_pos = [(cx, cy)] + [(cx + 66 * math.cos(math.radians(d)), cy - 66 * math.sin(math.radians(d))) for d in (0, 90, 180, 270)]
dots = "".join(f'<circle fill="{INK}" cx="{x:.1f}" cy="{y:.1f}" r="10"/>' for x, y in dot_pos)
b_sym = (f'<path fill="none" stroke="{INK}" stroke-width="12" stroke-linejoin="round" '
         f'd="M{" L".join(pts)}Z"/>{dots}')
save("b-symbol.svg", b_sym)

# C: Morning Bridge. Arch band + half sun rising on the horizon beneath it; optically centred.
cy2 = 162
c_sym = (f'<path fill="{INK}" d="{band(128, cy2, 104, 76)} M88 {cy2} A40 40 0 0 1 168 {cy2}Z"/>'
         f'<rect fill="{INK}" x="12" y="{cy2 + 14}" width="232" height="20" rx="10"/>')
save("c-symbol.svg", c_sym)

# Lockups (exploration only: live <text>, to be outlined in the kit).
WORD = ('<text x="288" y="160" font-family="Georgia, \'Times New Roman\', serif" font-size="92" '
        'font-weight="700" fill="#000">CareBridge</text>')
for k, body in (("a", a_sym), ("b", b_sym), ("c", c_sym)):
    save(f"{k}-lockup.svg", f'<g>{body}</g>{WORD}', w=820)
print("ok")
