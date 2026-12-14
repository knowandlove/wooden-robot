"""Independent check of the cut file: parse the SVG back into polygons and compare with the intended plan shapes."""
import re, math, json, sys
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/claude/robot/cad')
def arc_pts(p0, rx, ry, phi, fa, fs, p1, n=400):
    x1, y1 = p0; x2, y2 = p1
    dx, dy = (x1 - x2)/2, (y1 - y2)/2
    lam = dx*dx/(rx*rx) + dy*dy/(ry*ry)
    if lam > 1: rx *= math.sqrt(lam); ry *= math.sqrt(lam)
    num = max(rx*rx*ry*ry - rx*rx*dy*dy - ry*ry*dx*dx, 0); den = rx*rx*dy*dy + ry*ry*dx*dx
    co = (1 if fa != fs else -1)*math.sqrt(num/den) if den else 0
    cxp, cyp = co*rx*dy/ry, -co*ry*dx/rx; cx, cy = cxp + (x1 + x2)/2, cyp + (y1 + y2)/2
    t1 = math.atan2((dy - cyp)/ry, (dx - cxp)/rx); t2 = math.atan2((-dy - cyp)/ry, (-dx - cxp)/rx); dt = t2 - t1
    if fs and dt < 0: dt += 2*math.pi
    if not fs and dt > 0: dt -= 2*math.pi
    return [(cx + rx*math.cos(t1 + dt*i/n), cy + ry*math.sin(t1 + dt*i/n)) for i in range(1, n + 1)]
def path_poly(d):
    tok = re.findall(r'[MLAZ]|-?\d+\.?\d*', d); i = 0; pts = []; cur = None
    while i < len(tok):
        c = tok[i]; i += 1
        if c in 'ML': cur = (float(tok[i]), float(tok[i + 1])); i += 2; pts.append(cur)
        elif c == 'A':
            rx, ry, phi, fa, fs, x, y = map(float, tok[i:i + 7]); i += 7
            pts += arc_pts(cur, rx, ry, phi, int(fa), int(fs), (x, y)); cur = (x, y)
    return Polygon(pts)
def shapes(svg):
    root = ET.parse(svg).getroot(); ns = '{http://www.w3.org/2000/svg}'; out = []
    for el in root.iter():
        t = el.tag.replace(ns, '')
        if t == 'circle': out.append(('circle', Point(float(el.get('cx')), float(el.get('cy'))).buffer(float(el.get('r')), 64)))
        elif t == 'rect':
            x, y, w, hh, r = (float(el.get(k)) for k in ('x', 'y', 'width', 'height', 'rx'))
            out.append(('rect', box(x + r, y + r, x + w - r, y + hh - r).buffer(r, 32)))
        elif t == 'path': out.append(('path', path_poly(el.get('d'))))
    return out, root
if __name__ == '__main__':
    import pilltop as pt
    svg = '/home/claude/robot/fab/pill-top/pill-top-cut.svg'; sh, root = shapes(svg)
    W, H = float(root.get('width')[:-2]), float(root.get('height')[:-2]); print('sheet', W, H, 'elements', len(sh))
    for kind, g in sh: assert g.is_valid, kind
    big = sorted([g for k, g in sh if g.area > 20000], key=lambda g: g.centroid.y)             # the two outlines, upper piece first
    assert len(big) == 2
    for name, o, lower in (('upper', big[0], False), ('lower', big[1], True)):
        inner = [g for k, g in sh if g is not o and o.contains(g)]
        piece = o - unary_union(inner)
        want = pt.layer(lower)                                                                  # plan (x, z) -> page (z + cx, x + cy)
        cx, cy = o.centroid.x, (o.bounds[1] + o.bounds[3])/2
        wantp = affinity.translate(affinity.affine_transform(want, [0, 1, 1, 0, 0, 0]), pt.TP['margin'] + pt.TP['D']/2, (o.bounds[1] + o.bounds[3])/2)
        diff = piece.symmetric_difference(wantp).area
        b = o.bounds
        print(name, 'holes', len(inner), 'size', round(b[2] - b[0], 2), 'x', round(b[3] - b[1], 2), 'area', round(piece.area, 1), 'want', round(wantp.area, 1), 'mismatch mm2', round(diff, 2),
              'on sheet', b[0] >= 0 and b[1] >= 0 and b[2] <= W and b[3] <= H, 'edge margin', round(min(b[0], b[1], W - b[2], H - b[3]), 2))
        assert diff < 3.0, diff
    print('gap between pieces', round(big[0].distance(big[1]), 2))
    print('OK')
