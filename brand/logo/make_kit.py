"""CareBridge logo kit (direction A: Sprout). Writes brand/logo/kit/*.svg. Run: python make_kit.py
Needs fontTools (outlines the wordmark from Inter ExtraBold, SIL OFL, shipped with the mobile app)."""
import os

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "kit")
os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(HERE, "..", "..", "mobile", "node_modules", "@expo-google-fonts", "inter",
                    "800ExtraBold", "Inter_800ExtraBold.ttf")

# Palette (Night Desk)
INK, LEAF, SPROUT, PAPER = "#0f2a24", "#3d8b57", "#a8d5a2", "#f4efe2"
MARIGOLD, BLUSH, BONE = "#f2b63c", "#f1c4b8", "#ebe5d3"
W = 7  # outline weight on the 256 grid


def svg(body, w=256, h=256, title="CareBridge logo"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<title>{title}</title>{body}</svg>\n')


def save(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(text)


def lens(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    return f"M{x0} {y0} A{r} {r} 0 0 1 {x1} {y1} A{r} {r} 0 0 1 {x0} {y0}Z"


LEAF_L, LEAF_R = lens((116, 58), (66, 34), 32), lens((172, 30), (120, 58), 32)
PHONE_T = 'transform="rotate(10 186 196)"'
TICK = "M172 192 L183 203 L201 180"


def stroke(color, w=W):
    return f'stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'


def sprout(ink=INK):
    """Full-colour master."""
    s = stroke(ink)
    return (f'<path d="M118 82 L118 56" fill="none" {s}/>'
            f'<path d="{LEAF_L}" fill="{LEAF}" {s}/><path d="{LEAF_R}" fill="{SPROUT}" {s}/>'
            f'<ellipse cx="118" cy="148" rx="84" ry="70" fill="{PAPER}" {s}/>'
            f'<circle cx="84" cy="142" r="9" fill="{ink}"/><circle cx="136" cy="142" r="9" fill="{ink}"/>'
            f'<ellipse cx="72" cy="168" rx="10" ry="6" fill="{BLUSH}"/><ellipse cx="148" cy="168" rx="10" ry="6" fill="{BLUSH}"/>'
            f'<path d="M98 166 Q110 177 122 166" fill="none" {s}/>'
            f'<g {PHONE_T}><rect x="152" y="140" width="68" height="104" rx="15" fill="{ink}" {s}/>'
            f'<rect x="161" y="152" width="50" height="78" rx="7" fill="{PAPER}"/>'
            f'<path d="{TICK}" fill="none" {stroke(LEAF, 9)}/></g>'
            f'<circle cx="160" cy="216" r="17" fill="{LEAF}" {s}/>')


def sticker(body_fn=sprout, pad=12, color=PAPER):
    """Silhouette halo for dark backgrounds: every shape re-drawn fat in `color` behind the mark."""
    s = stroke(color, W + 2 * pad)
    halo = (f'<path d="M118 82 L118 56" fill="none" {s}/>'
            f'<path d="{LEAF_L}" fill="{color}" {s}/><path d="{LEAF_R}" fill="{color}" {s}/>'
            f'<ellipse cx="118" cy="148" rx="84" ry="70" fill="{color}" {s}/>'
            f'<g {PHONE_T}><rect x="152" y="140" width="68" height="104" rx="15" fill="{color}" {s}/></g>'
            f'<circle cx="160" cy="216" r="17" fill="{color}" {s}/>')
    return halo + body_fn()


def phone_cutout(m=6):
    """Polygon of the rotated phone (grown by m) so lines behind it can be clipped away."""
    import math
    a, (cx, cy) = math.radians(10), (186, 196)
    pts = []
    for x, y in ((152 - m, 140 - m), (220 + m, 140 - m), (220 + m, 244 + m), (152 - m, 244 + m)):
        dx, dy = x - cx, y - cy
        pts.append(f"{cx + dx * math.cos(a) - dy * math.sin(a):.1f} {cy + dx * math.sin(a) + dy * math.cos(a):.1f}")
    return "M" + " L".join(pts) + "Z"


def mono(ink=INK):
    """One-colour: outlines + solid details, open fills (works on any light background)."""
    s = stroke(ink)
    return (f'<defs><clipPath id="nophone"><path clip-rule="evenodd" d="M-20 -20 H276 V276 H-20Z {phone_cutout()}"/>'
            f'</clipPath></defs>'
            f'<path d="M118 82 L118 56" fill="none" {s}/>'
            f'<path d="{LEAF_L}" fill="{ink}" {s}/><path d="{LEAF_R}" fill="none" {s}/>'
            f'<ellipse cx="118" cy="148" rx="84" ry="70" fill="none" clip-path="url(#nophone)" {s}/>'
            f'<circle cx="84" cy="142" r="9" fill="{ink}"/><circle cx="136" cy="142" r="9" fill="{ink}"/>'
            f'<path d="M98 166 Q110 177 122 166" fill="none" {s}/>'
            f'<g {PHONE_T}><path fill="{ink}" fill-rule="evenodd" d="M167 140 H205 A15 15 0 0 1 220 155 V229 '
            f'A15 15 0 0 1 205 244 H167 A15 15 0 0 1 152 229 V155 A15 15 0 0 1 167 140Z '
            f'M168 152 H204 A7 7 0 0 1 211 159 V223 A7 7 0 0 1 204 230 H168 A7 7 0 0 1 161 223 V159 A7 7 0 0 1 168 152Z"/>'
            f'<path d="{TICK}" fill="none" {stroke(ink, 9)}/></g>'
            f'<circle cx="160" cy="216" r="17" fill="{ink}"/>')


def small(ink=INK):
    """16-48 px cut: head + sprout + face only, heavier outline, no phone or cheeks."""
    s = stroke(ink, 12)
    return (f'<path d="M128 92 L128 62" fill="none" {s}/>'
            f'<path d="{lens((126, 64), (64, 30), 40)}" fill="{LEAF}" {s}/>'
            f'<path d="{lens((192, 30), (130, 64), 40)}" fill="{SPROUT}" {s}/>'
            f'<ellipse cx="128" cy="162" rx="100" ry="78" fill="{PAPER}" {s}/>'
            f'<circle cx="94" cy="156" r="13" fill="{ink}"/><circle cx="162" cy="156" r="13" fill="{ink}"/>'
            f'<path d="M110 190 Q128 206 146 190" fill="none" {s}/>')


# ---- wordmark: "CareBridge" outlined from Inter ExtraBold, with the font's own pair kerning
font = TTFont(FONT)
gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
UPM = font["head"].unitsPerEm
CAP = font["OS/2"].sCapHeight


def kerning():
    pairs = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if getattr(st, "LookupType", None) != 2 and type(st).__name__ != "PairPos":
                continue
            if st.Format == 1:
                for i, first in enumerate(st.Coverage.glyphs):
                    for pvr in st.PairSet[i].PairValueRecord:
                        if pvr.Value1 and getattr(pvr.Value1, "XAdvance", 0):
                            pairs.setdefault((first, pvr.SecondGlyph), pvr.Value1.XAdvance)
            elif st.Format == 2:
                c1, c2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs
                for first in st.Coverage.glyphs:
                    rec = st.Class1Record[c1.get(first, 0)]
                    for second in set(cmap.values()):
                        v = rec.Class2Record[c2.get(second, 0)].Value1
                        if v and getattr(v, "XAdvance", 0):
                            pairs.setdefault((first, second), v.XAdvance)
    return pairs


def wordmark(text, cap_px, x0, baseline, color, track=-0.012):
    kern = kerning()
    scale = cap_px / CAP
    pen = SVGPathPen(gs)
    x, names = 0, [cmap[ord(ch)] for ch in text]
    for i, g in enumerate(names):
        gs[g].draw(TransformPen(pen, (scale, 0, 0, -scale, x0 + x * scale, baseline)))
        x += hmtx[g][0] + track * UPM + (kern.get((g, names[i + 1]), 0) if i + 1 < len(names) else 0)
    width = (x - track * UPM) * scale
    return f'<path fill="{color}" d="{pen.getCommands()}"/>', width


# ---- write the kit
CAPH = 92                                       # wordmark cap height on the 256 grid
wm, wm_w = wordmark("CareBridge", CAPH, 0, CAPH, INK)
wm_rev, _ = wordmark("CareBridge", CAPH, 0, CAPH, BONE)
save("carebridge-symbol.svg", svg(sprout()))
save("carebridge-symbol-mono.svg", svg(mono(), title="CareBridge logo, one colour"))
save("carebridge-symbol-on-dark.svg", svg(f'<g transform="translate(128 128) scale(.86) translate(-128 -128)">{sticker()}</g>',
                                         title="CareBridge logo for dark backgrounds"))
save("carebridge-symbol-small.svg", svg(small(), title="CareBridge logo, small sizes"))
save("carebridge-wordmark.svg", svg(wm, w=round(wm_w) + 4, h=CAPH + 30, title="CareBridge wordmark"))

GAP, BASE = 30, 190                             # space between symbol and name; baseline sits on the face's chin line
hw = round(248 + GAP + wm_w + 8)
save("carebridge-horizontal.svg", svg(f'{sprout()}<g transform="translate({248 + GAP} {BASE - CAPH})">{wm}</g>', w=hw))
save("carebridge-horizontal-on-dark.svg",
     svg(f'<g transform="translate(128 128) scale(.86) translate(-128 -128)">{sticker()}</g>'
         f'<g transform="translate({248 + GAP} {BASE - CAPH})">{wm_rev}</g>', w=hw, title="CareBridge logo for dark backgrounds"))
sw = round(max(256, wm_w * 0.72) + 16)
save("carebridge-stacked.svg",
     svg(f'<g transform="translate({(sw - 256) / 2} 0)">{sprout()}</g>'
         f'<g transform="translate({(sw - wm_w * 0.72) / 2} 270) scale(.72)">{wm}</g>', w=sw, h=270 + round(CAPH * .72) + 26))
save("carebridge-stacked-on-dark.svg",
     svg(f'<g transform="translate({(sw - 256) / 2} 0) translate(128 128) scale(.86) translate(-128 -128)">{sticker()}</g>'
         f'<g transform="translate({(sw - wm_w * 0.72) / 2} 270) scale(.72)">{wm_rev}</g>', w=sw, h=270 + round(CAPH * .72) + 26,
         title="CareBridge logo for dark backgrounds"))

# App icon (square, no transparency: iOS masks the corners; Android gets the foreground + background colour)
save("app-icon.svg", svg(f'<rect width="256" height="256" fill="{MARIGOLD}"/>'
                         f'<g transform="translate(128 132) scale(.7) translate(-128 -137)">{sprout()}</g>', title="CareBridge app icon"))
save("app-icon-android-foreground.svg",
     svg(f'<g transform="translate(128 132) scale(.56) translate(-128 -137)">{sprout()}</g>', title="CareBridge adaptive icon foreground"))
save("splash-icon.svg", svg(f'<g transform="translate(128 132) scale(.8) translate(-128 -137)">{sticker()}</g>', title="CareBridge splash"))
print(f"ok  wordmark width {wm_w:.0f}  files: {sorted(os.listdir(OUT))}")
