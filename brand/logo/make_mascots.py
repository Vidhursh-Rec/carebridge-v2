"""Round 2: Delegator-style mascot logos (flat, dark outline) in Night Desk colours. Run: python make_mascots.py"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mascots")
os.makedirs(OUT, exist_ok=True)

INK = "#0f2a24"      # bottle (outline + wordmark)
GREEN = "#3d8b57"    # leaf
LIGHT = "#a8d5a2"    # light leaf
CREAM = "#f4efe2"    # paper
MARI = "#f2b63c"     # marigold
BLUSH = "#f1c4b8"
SKIN = "#e3a97f"
HAIR = "#d9d4c7"
RED = "#c8412f"
S = f'stroke="{INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"'
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 256" width="{w}" height="256">'


def save(name, body, w=256):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(HEAD.format(w=w) + body + "</svg>\n")


def lens(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    return f"M{x0} {y0} A{r} {r} 0 0 1 {x1} {y1} A{r} {r} 0 0 1 {x0} {y0}Z"


def face(cx, cy, ex=26, glasses=False):
    """Eyes, smile, cheeks."""
    out = ""
    for x in (cx - ex, cx + ex):
        if glasses:
            out += f'<circle cx="{x}" cy="{cy}" r="19" fill="{CREAM}" fill-opacity=".55" {S}/>'
        out += f'<circle cx="{x}" cy="{cy}" r="{6 if glasses else 9}" fill="{INK}"/>'
    if glasses:
        out += f'<path d="M{cx - ex + 19} {cy} L{cx + ex - 19} {cy}" {S}/>'
    out += (f'<ellipse cx="{cx - ex - 12}" cy="{cy + 26}" rx="10" ry="6" fill="{BLUSH}"/>'
            f'<ellipse cx="{cx + ex + 12}" cy="{cy + 26}" rx="10" ry="6" fill="{BLUSH}"/>'
            f'<path d="M{cx - 12} {cy + 24} Q{cx} {cy + 35} {cx + 12} {cy + 24}" fill="none" {S}/>')
    return out


def phone(hand):
    """Phone held at bottom right, screen shows the 'dose done' tick."""
    return (f'<g transform="rotate(10 186 196)">'
            f'<rect x="152" y="140" width="68" height="104" rx="15" fill="{INK}" {S}/>'
            f'<rect x="161" y="152" width="50" height="78" rx="7" fill="{CREAM}"/>'
            f'<path d="M172 192 L183 203 L201 180" fill="none" stroke="{GREEN}" stroke-width="9" '
            f'stroke-linecap="round" stroke-linejoin="round"/></g>'
            f'<circle cx="160" cy="216" r="17" fill="{hand}" {S}/>')


sprout = (f'<path d="M118 82 L118 56" fill="none" {S}/>'
          f'<path d="{lens((116, 58), (66, 34), 32)}" fill="{GREEN}" {S}/>'
          f'<path d="{lens((172, 30), (120, 58), 32)}" fill="{LIGHT}" {S}/>'
          f'<ellipse cx="118" cy="148" rx="84" ry="70" fill="{CREAM}" {S}/>'
          + face(110, 142) + phone(GREEN))

paati = (f'<circle cx="118" cy="62" r="24" fill="{HAIR}" {S}/>'
         f'<ellipse cx="118" cy="152" rx="80" ry="72" fill="{SKIN}" {S}/>'
         f'<path d="M40 150 Q44 82 118 80 Q192 82 196 150 Q176 108 118 106 Q60 108 40 150Z" fill="{HAIR}" {S}/>'
         f'<circle cx="118" cy="124" r="5.5" fill="{RED}"/>'
         + face(112, 150, ex=27, glasses=True) + phone(SKIN))

bunny = (f'<g transform="rotate(-14 88 70)"><ellipse cx="88" cy="62" rx="20" ry="50" fill="{CREAM}" {S}/>'
         f'<ellipse cx="88" cy="66" rx="8" ry="32" fill="{BLUSH}"/></g>'
         f'<g transform="rotate(14 150 70)"><ellipse cx="150" cy="62" rx="20" ry="50" fill="{CREAM}" {S}/>'
         f'<ellipse cx="150" cy="66" rx="8" ry="32" fill="{BLUSH}"/></g>'
         f'<ellipse cx="118" cy="156" rx="82" ry="66" fill="{CREAM}" {S}/>'
         + face(110, 150) + phone(CREAM))

WORD = (f'<text x="272" y="162" font-family="\'Segoe UI\', Arial, sans-serif" font-size="94" font-weight="800" '
        f'letter-spacing="-2" fill="{INK}">CareBridge</text>')
for k, body in (("a", sprout), ("b", paati), ("c", bunny)):
    save(f"{k}-symbol.svg", body)
    save(f"{k}-lockup.svg", body + WORD, w=820)
print("ok")
