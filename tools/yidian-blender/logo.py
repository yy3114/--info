"""順流扭蛋機 logo：python logo.py <MochiyPopOne-Regular.ttf> <media_dir> <shapes.json>
輸出 logo.svg（橫式）、logo-white.svg（深色底用）、logo-mark.svg（圖形），以及給 map.py 做立體招牌的形狀。字型 Mochiy Pop One（SIL OFL 1.1）已轉外框"""
import sys, json, math
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity as A
F, D, J = sys.argv[1:4]; f = TTFont(F); gs = f.getGlyphSet(); cm = f.getBestCmap(); em = f['head'].unitsPerEm
def contours(ch):
    p = DecomposingRecordingPen(gs); gs[cm[ord(ch)]].draw(p); out = []; c = []
    for op, a in p.value:
        if op == 'moveTo': c = [a[0]]
        elif op == 'lineTo': c.append(a[0])
        elif op == 'qCurveTo':
            pts = [c[-1]] + list(a); s = pts[0]
            for i in range(1, len(pts) - 1):
                q = pts[i]; e = pts[i + 1] if i == len(pts) - 2 else ((q[0] + pts[i + 1][0]) / 2, (q[1] + pts[i + 1][1]) / 2)
                c += [((1 - t) ** 2 * s[0] + 2 * t * (1 - t) * q[0] + t * t * e[0], (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * q[1] + t * t * e[1]) for t in (k / 8 for k in range(1, 9))]; s = e
        elif op == 'curveTo':
            s = c[-1]; q, w, e = a
            c += [tuple((1 - t) ** 3 * s[i] + 3 * t * (1 - t) ** 2 * q[i] + 3 * t * t * (1 - t) * w[i] + t ** 3 * e[i] for i in (0, 1)) for t in (k / 10 for k in range(1, 11))]
        elif op in ('closePath', 'endPath') and len(c) > 2: out.append([(x / em, y / em) for x, y in c])
    return out
def glyph(ch):
    P = [(Polygon(c).buffer(0), sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))) for c in contours(ch)]
    m = max(P, key=lambda x: abs(x[1]))[1] > 0; s = unary_union([p for p, a in P if (a > 0) == m]); h = [p for p, a in P if (a > 0) != m]
    return s.difference(unary_union(h)) if h else s
def drop(x, y, r, rot):   # 水滴：尖端朝上，rot 為傾斜角
    n = [(0, 2.05 * r)] + [(r * math.sin(t), -r * math.cos(t)) for t in (math.radians(d) for d in range(118, -119, -4))]
    return A.translate(A.rotate(Polygon(n).buffer(r * .12).buffer(-r * .08), rot, origin=(0, 0)), x, y)
def circle(x, y, r): return Point(x, y).buffer(r, 64)
# 字標
word, drops, x = [], [], 0
for ch, z, dy, rot in (('順', 1.12, .02, 2), ('流', 1.12, .05, 0), ('扭', 1, .035, -2), ('蛋', 1, -.01, 1), ('機', 1, -.03, -2)):
    g = glyph(ch); parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]; dr = []
    if ch == '流':   # 三點水改成水滴
        w = sorted([p for p in parts if p.centroid.x < .3 and p.bounds[2] < .42], key=lambda p: -p.centroid.y); parts = [p for p in parts if p not in w]; assert len(w) == 3, len(w)
        dr = [drop(p.centroid.x + dx, p.centroid.y - .025, r, a) for p, dx, r, a in zip(w, (.0, -.015, .0), (.066, .066, .082), (38, 38, -28))]
    x0, y0, x1, y1 = unary_union(parts + dr).bounds
    T = lambda p: A.translate(A.rotate(A.scale(p, z, z, origin=(x0, .38)), rot, origin=((x0 + x1) / 2, .38)), x - x0, dy - .38)
    word += [T(p) for p in parts]; drops += [T(p) for p in dr]; x += (x1 - x0) * z + .065
W = x - .065; word = unary_union(word); drops = unary_union(drops)
# 圖形：扭蛋，半徑 1
seam = lambda x, d=0: .2 * math.sin(-x * 2.5) - .16 * x - .02 - d
xs = [-1.2 + 2.4 * i / 96 for i in range(97)]; band = lambda a, b: Polygon([(x, seam(x, a)) for x in xs] + [(x, seam(x, b)) for x in reversed(xs)])
inn = circle(0, 0, .89)
mark = {'ring': circle(0, 0, 1), 'shell': inn.intersection(band(-3, 0)), 'water': inn.intersection(band(0, 3)), 'w1': inn.intersection(band(.27, .41)), 'w2': inn.intersection(band(.58, .67)),
  'lip': band(-.125, .125).intersection(circle(0, 0, 1.13)).buffer(-.03).buffer(.03, 16), 'lipin': band(-.055, .055).intersection(circle(0, 0, 1.055)).buffer(-.02).buffer(.02, 16),
  'drop': drop(.24, .36, .165, -14), 'shine': LineString([(.66 * math.cos(t), .66 * math.sin(t)) for t in (math.radians(d) for d in range(116, 154, 3))]).buffer(.06)}
# 字下的水流
def stream(x0, x1, y, amp, ph, w):
    up, dn = [], []
    for i in range(121):
        t = i / 120; q = x0 + (x1 - x0) * t; c = y + amp * math.sin(q * 3.1 + ph); h = w * min(1, t * 6, (1 - t) * 3) ** .7; up.append((q, c + h)); dn.append((q, c - h))
    return Polygon(up + dn[::-1]).buffer(0)
S1 = stream(-.02, W + .02, -.66, .035, 1.2, .036); S2 = stream(.55, W - .5, -.77, .03, 2.2, .018)
def path(g, ox, oy, k):
    r = lambda c: 'M' + 'L'.join(f'{ox + a * k:.1f} {oy - b * k:.1f}' for a, b in list(c.coords)[:-1]) + 'Z'
    return ''.join(r(p.exterior) + ''.join(r(h) for h in p.interiors) for p in (g.geoms if hasattr(g, 'geoms') else [g]) if not p.is_empty)
C = dict(navy='#0b3a4a', teal='#12808a', aqua='#7fd6e4', pale='#d9f5f8', cream='#fff7e6', red='#e2452f', yel='#ffc93c')
def msvg(ox, oy, k, dark):
    m = simple(mark); return ''.join(f'<path fill="{c}" fill-rule="evenodd" d="{path(m[n], ox, oy, k)}"/>' for n, c in (('ring', C['cream'] if dark else C['navy']), ('shell', C['red']), ('water', C['teal']), ('w1', C['aqua']), ('w2', C['pale']), ('lip', C['cream'] if dark else C['navy']), ('lipin', C['yel']), ('drop', C['cream']), ('shine', '#ffb3a0')))
def simple(d): return {n: g.simplify(.002) for n, g in d.items()}
def full(dark):
    k = 200; H = 420; ox = 20 + 180; mk = msvg(ox, H / 2, 180, dark); wx = ox + 180 + 50; wy = H / 2 - 20; s = 250 
    a = (word, C['cream'] if dark else C['navy']), (drops, C['aqua'] if dark else C['teal']), (S1, C['aqua'] if dark else C['teal']), (S2, C['teal'] if dark else C['aqua'])
    w = wx + W * s + 24
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {H}" role="img" aria-label="順流扭蛋機">{mk}' + ''.join(f'<path fill="{c}" fill-rule="evenodd" d="{path(g.simplify(.0015), wx, wy, s)}"/>' for g, c in a) + '</svg>'
open(D + '/logo.svg', 'w').write(full(False)); open(D + '/logo-white.svg', 'w').write(full(True))
open(D + '/logo-mark.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="順流扭蛋機">{msvg(200, 200, 190, False)}</svg>')
def poly(g): return [[list(map(list, list(c.coords)[:-1])) for c in [p.exterior, *p.interiors]] for p in (g.geoms if hasattr(g, 'geoms') else [g]) if not p.is_empty]
json.dump({'W': W, 'word': poly(word.buffer(-.014).simplify(.003).buffer(0)), 'drops': poly(drops.simplify(.002)), 'line': poly(unary_union([word, drops]).buffer(.05, 12).simplify(.003)), **{n: poly(g.simplify(.003)) for n, g in mark.items()}}, open(J, 'w'))
print('字寬', round(W, 2))
