"""SteerSight logo generator (SW_NAME sets the name): a meshed S (a world model's surface mesh) with a catheter
threaded through it that continues as the underline of 'teerSight'."""
import os, sys, numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.basePen import BasePen
from scipy.spatial import Delaunay
from matplotlib.path import Path
from skimage.morphology import skeletonize
from skimage.draw import polygon as rpoly

FONT = os.environ.get('SW_FONT', '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf')
font = TTFont(FONT); gs = font.getGlyphSet(); upm = font['head'].unitsPerEm
cap = font['OS/2'].sCapHeight
blob = hb.Blob.from_file_path(FONT); face = hb.Face(blob); hbf = hb.Font(face)
buf = hb.Buffer(); NAME = os.environ.get('SW_NAME', 'SteerSight'); PFX = NAME.lower()
buf.add_str(NAME); buf.guess_segment_properties()
hb.shape(hbf, buf, {'kern': True, 'liga': True})
order = font.getGlyphOrder()

# Layout in font units, y up; then SVG transform flips.
glyphs, x = [], 0
for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
    glyphs.append((order[info.codepoint], x + pos.x_offset)); x += pos.x_advance
text_end = x
S_name, S_x = glyphs[0]

class Flat(BasePen):
    def __init__(s, gs, step=12): super().__init__(gs); s.c=[]; s.cur=None; s.step=step
    def _moveTo(s,p): s.c.append([p]); s.cur=p
    def _lineTo(s,p):
        a=np.array(s.cur); b=np.array(p); n=max(1,int(np.linalg.norm(b-a)/s.step))
        for t in np.linspace(0,1,n+1)[1:]: s.c[-1].append(tuple(a+(b-a)*t))
        s.cur=p
    def _curveToOne(s,p1,p2,p3):
        p0=np.array(s.cur); P=[p0,np.array(p1),np.array(p2),np.array(p3)]
        L=sum(np.linalg.norm(P[i+1]-P[i]) for i in range(3)); n=max(2,int(L/s.step))
        for t in np.linspace(0,1,n+1)[1:]:
            q=(1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]; s.c[-1].append(tuple(q))
        s.cur=p3
    def _qCurveToOne(s,p1,p2):
        p0=s.cur; c1=(p0[0]+2/3*(p1[0]-p0[0]),p0[1]+2/3*(p1[1]-p0[1])); c2=(p2[0]+2/3*(p1[0]-p2[0]),p2[1]+2/3*(p1[1]-p2[1]))
        s._curveToOne(c1,c2,p2)
    def _closePath(s): pass

fp = Flat(gs); gs[S_name].draw(fp)
outline = np.array(fp.c[0])            # S is one contour
poly = Path(outline)

# Mesh: boundary samples + jittered interior points, Delaunay, keep inside.
rng = np.random.default_rng(7)
spacing = float(sys.argv[1]) if len(sys.argv) > 1 else 150.0
d = np.cumsum(np.r_[0, np.linalg.norm(np.diff(outline, axis=0), axis=1)])
bpts = np.array([outline[np.searchsorted(d, s) % len(outline)] for s in np.arange(0, d[-1], spacing * 0.85)])
xmin, ymin = outline.min(0); xmax, ymax = outline.max(0)
gx, gy = np.meshgrid(np.arange(xmin, xmax, spacing), np.arange(ymin, ymax, spacing * 0.87))
gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * spacing / 2
ip = np.c_[gx.ravel(), gy.ravel()] + rng.uniform(-0.28, 0.28, (gx.size, 2)) * spacing
ip = ip[poly.contains_points(ip, radius=-spacing * 0.35)]
pts = np.r_[bpts, ip]
tri = Delaunay(pts).simplices
cent = pts[tri].mean(1)
keep = poly.contains_points(cent, radius=-1)
# also drop slivers outside concavities: test edge midpoints
mids = np.concatenate([(pts[tri[:, i]] + pts[tri[:, (i + 1) % 3]]) / 2 for i in range(3)])
mid_in = poly.contains_points(mids, radius=8).reshape(3, -1).all(0)
# keep every triangle touching the glyph; the glyph's own outline clips them
near = poly.contains_points(cent, radius=spacing) | poly.contains_points(cent, radius=-spacing)
tri = tri[near]

# Centerline: skeleton of the rasterized S, ordered top terminal -> bottom terminal.
sc = 0.5
W = int((xmax - xmin) * sc) + 20; H = int((ymax - ymin) * sc) + 20
img = np.zeros((H, W), bool)
rr, cc = rpoly((ymax - outline[:, 1]) * sc + 10, (outline[:, 0] - xmin) * sc + 10, img.shape); img[rr, cc] = True
sk = skeletonize(img); ys, xs = np.nonzero(sk); P = set(zip(ys, xs))
def nb(p): return [(p[0]+a, p[1]+b) for a in (-1,0,1) for b in (-1,0,1) if (a or b) and (p[0]+a, p[1]+b) in P]
ends = [p for p in P if len(nb(p)) == 1]
start = min(ends, key=lambda p: p[0] * 3 - p[1])       # top-right end
path = [start]; seen = {start}
while True:
    n = [q for q in nb(path[-1]) if q not in seen]
    if not n: break
    path.append(n[0]); seen.add(n[0])
cl = np.array([(c - 10) / sc + xmin for r, c in path]), np.array([ymax - (r - 10) / sc for r, c in path])
cl = np.c_[cl[0], cl[1]]
trim = len(cl) // 12; cl = cl[trim:len(cl) - trim]          # drop the skeleton's end spurs
k = 14; cl = np.array([cl[max(0, i - k):i + k + 1].mean(0) for i in range(len(cl))])[k:len(cl) - k:6]
# extend both ends to the outline along their tangents
def extend(a, b):
    t = (a - b) / np.linalg.norm(a - b); p = a.copy()
    while poly.contains_points([p + t * 10])[0]: p = p + t * 10
    return p - t * 70
def ext_pts(a, b):
    e = extend(a, b); n = max(1, int(np.linalg.norm(e - a) / 40))
    return [a + (e - a) * i / n for i in range(n, 0, -1)]
cl = np.r_[ext_pts(cl[0], cl[4]), cl]
# Leave the S before its lower terminal turns upward, so the exit flows down.
low = int(np.argmin(cl[:, 1]))     # lowest point of the bottom bowl (font y is up)
cut = low + int((len(cl) - low) * 0.18); cl = cl[:cut]

# To SVG coordinates (y down), size by scale s, origin margin m.
s = 0.1; m = 40
def T(p): return (m + (p[0]) * s, m + (ymax - p[1]) * s)
base_y = m + ymax * s                   # baseline (font y=0)
cat_w = 0.044 * upm * s
under_y = base_y + 0.13 * cap * s + cat_w
endE = np.array(T(cl[-1])); prevE = np.array(T(cl[-4]))
tE = (endE - prevE) / np.linalg.norm(endE - prevE)
under_end = m + text_end * s + 0.02 * upm * s
c1 = endE + tE * 0.22 * cap * s
U0 = np.array([endE[0] + 0.10 * cap * s, under_y])
c2 = U0 + np.array([-0.30 * cap * s, 0])
cat = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in (T(p) for p in cl))
cat += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {U0[0]:.1f},{U0[1]:.1f}'
cat_head = cat
# The underline steers around each descender (the g of Sight), keeping the same
# distance from the letter as it keeps from the baseline, with rounded joins.
from scipy import ndimage
dip_bottom = under_y
off = under_y - base_y                            # centerline distance below the letters
for gname, gx in glyphs[1:]:
    if gname not in ('g', 'j', 'p', 'q', 'y'):
        continue
    d_fg = Flat(gs, step=4); gs[gname].draw(d_fg)
    d_contours = [np.array([(m + (gx + p[0]) * s, base_y - p[1] * s) for p in d_c]) for d_c in d_fg.c]
    d_allp = np.vstack(d_contours)
    d_rf = off * float(os.environ.get('SW_FILLET', '2.2'))                                # fillet radius where it leaves and rejoins the line
    d_pad = (off + d_rf) * 3
    d_x_lo, d_x_hi = d_allp[:, 0].min() - d_pad, d_allp[:, 0].max() + d_pad
    d_y_lo, d_y_hi = base_y - d_pad, d_allp[:, 1].max() + off + d_rf + 8
    d_k = 6.0                                       # raster pixels per SVG unit
    d_W, d_H = int((d_x_hi - d_x_lo) * d_k), int((d_y_hi - d_y_lo) * d_k)
    d_solid = np.zeros((d_H, d_W), bool)
    for d_c in d_contours:                            # even-odd fill, so the counter stays open
        d_rr, d_cc = rpoly((d_c[:, 1] - d_y_lo) * d_k, (d_c[:, 0] - d_x_lo) * d_k, d_solid.shape)
        d_solid[d_rr, d_cc] ^= True
    d_solid[: int((base_y - d_y_lo) * d_k), :] = True   # everything above the baseline counts as letter
    d_near = ndimage.distance_transform_edt(~d_solid) / d_k <= off + d_rf     # dilate by off + d_rf
    d_keep = ndimage.distance_transform_edt(d_near) / d_k > d_rf              # erode by d_rf: rounded joins
    d_cols = np.where(d_keep.any(0))[0]
    d_xs = d_x_lo + d_cols / d_k
    d_ys = np.array([d_y_lo + (np.where(d_keep[:, d_c])[0].max() + 0.5) / d_k for d_c in d_cols])
    d_sel = d_ys > under_y + 0.05                     # just the excursion below the straight line
    if not d_sel.any():
        continue
    d_a, d_b = np.where(d_sel)[0][[0, -1]]
    d_xs, d_ys = d_xs[d_a:d_b + 1], ndimage.uniform_filter1d(d_ys[d_a:d_b + 1], 9, mode='nearest')
    d_step = max(1, int(d_k))                         # about one point per SVG unit
    d_pts = list(zip(d_xs[::d_step], d_ys[::d_step])) + [(d_xs[-1], d_ys[-1])]
    cat += f' L{d_pts[0][0]:.1f},{under_y:.1f} ' + ' '.join(f'L{x:.1f},{y:.1f}' for x, y in d_pts) + f' L{d_pts[-1][0]:.1f},{under_y:.1f}'
    dip_bottom = max(dip_bottom, d_ys.max())
cat += f' L{under_end:.1f},{under_y:.1f}'

def glyph_path(name, gx):
    pen = SVGPathPen(gs); gs[name].draw(TransformPen(pen, (s, 0, 0, -s, m + gx * s, base_y)))
    return pen.getCommands()

Wsvg = under_end + m + cat_w; Hsvg = dip_bottom + m * 0.9
GOLD = '#FFCC33'  # UMN gold  # radiopaque marker bands
def svg(ink, cath, facet, edge, bg=None, mark_only=False, knock='#FFFFFF'):
    out = []
    facets = []
    for t_ in tri:
        q = [T(pts[i]) for i in t_]
        a = rng.uniform(0.62, 1.0) if facet else 0
        facets.append(f'<path d="M{q[0][0]:.1f},{q[0][1]:.1f}L{q[1][0]:.1f},{q[1][1]:.1f}L{q[2][0]:.1f},{q[2][1]:.1f}Z" fill-opacity="{a:.2f}"/>')
    out.append(f'<defs><clipPath id="sclip"><path d="{glyph_path(S_name, S_x)}"/></clipPath></defs>')
    out.append(f'<g clip-path="url(#sclip)" fill="{facet}" stroke="{edge}" stroke-width="0.9" stroke-linejoin="round">' + ''.join(facets) + '</g>')
    vis = set(tri.ravel())
    out.append(f'<path d="{cat}" fill="none" stroke="{cath}" stroke-width="{cat_w:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<path d="{cat}" pathLength="1000" fill="none" stroke="{GOLD}" stroke-width="{cat_w*1.02:.1f}" stroke-dasharray="0 16 6 6 6 3000"/>')
    if not mark_only:
        seer = os.environ.get('SW_SEER')
        # Glyphs that descend through the underline (g, j, p, q, y) get a knockout in the
        # background color, so the catheter passes behind them.
        desc = [(n, gx) for i, (n, gx) in enumerate(glyphs) if i > 0 and n in ('g', 'j', 'p', 'q', 'y')]
        if desc and os.environ.get('SW_KNOCKOUT'):
            out.append(f'<g fill="none" stroke="{knock}" stroke-width="{cat_w*0.9:.1f}" stroke-linejoin="round">' + ''.join(f'<path d="{glyph_path(n, gx)}"/>' for n, gx in desc) + '</g>')
        out.append(f'<g fill="{ink}">' + ''.join(f'<path d="{glyph_path(n, gx)}"' + (' fill-opacity="0.38"' if seer and i == 1 else '') + '/>' for i, (n, gx) in enumerate(glyphs) if i > 0) + '</g>')
    return out

def write(fn, ink, cath, facet, edge, bg=None, knock=None):
    body = svg(ink, cath, facet, edge, bg, knock=knock or bg or '#FFFFFF')
    rect = f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ''
    open(fn, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wsvg:.0f} {Hsvg:.0f}" role="img" aria-label="{NAME}"><title>{NAME}</title>{rect}' + ''.join(body) + '</svg>\n')

import os
INK = os.environ.get('SW_INK', '#0B1F3A')        # navy
GROUND = os.environ.get('SW_GROUND', '#0B1F3A')  # dark backgrounds
MAROON = os.environ.get('SW_CATH', '#E8473C')  # the catheter on light (arterial coral)
CATH_DK = os.environ.get('SW_CATH_DK', '#FF6B5E')  # the catheter on dark
write(f'{PFX}-logo.svg', INK, MAROON, os.environ.get('SW_FACET', '#0B1F3A'), '#FFFFFF')
write(f'{PFX}-logo-dark.svg', '#FFFFFF', CATH_DK, '#FFFFFF', GROUND, bg=GROUND)
write(f'{PFX}-logo-ondark.svg', '#FFFFFF', CATH_DK, '#FFFFFF', '#0D1117', knock='#0D1117')
print('size', round(Wsvg), round(Hsvg), 'triangles', len(tri), 'centerline pts', len(cl))

# Square mark for avatars: the meshed S with a short catheter tail, on navy.
sx0, sy0 = T((xmin, ymax)); sx1, sy1 = T((xmax, ymin))
tail_end = sx1 + 0.05 * cap * s
cat_full = cat
cat = cat_head + f' L{tail_end:.1f},{under_y:.1f}'
body = svg('#FFFFFF', CATH_DK, '#FFFFFF', GROUND, mark_only=True)
cx = (min(sx0, endE[0] - 10) + tail_end) / 2; cy = (sy0 + under_y) / 2
side = max(tail_end - min(sx0, endE[0] - 10), under_y - sy0) * 1.34
open(f'{PFX}-avatar.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cx-side/2:.1f} {cy-side/2:.1f} {side:.1f} {side:.1f}" role="img" aria-label="{NAME}">'
    f'<title>{NAME}</title><rect x="{cx-side/2:.1f}" y="{cy-side/2:.1f}" width="{side:.1f}" height="{side:.1f}" fill="{GROUND}"/>' + ''.join(body) + '</svg>\n')
cat = cat_full
