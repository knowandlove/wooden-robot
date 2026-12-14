"""Can a rigid plug be fed up the back of the neck? A plan in the (Y, Z) cut: the plug's wide side lies along X, so in this cut it is
a rectangle thick x long that may move and tilt. Obstacles = everything solid within the plug's width (worst case)."""
import sys; sys.path.insert(0, '/home/claude/robot/cad')
import numpy as np, math
import neck2 as n
from PIL import Image, ImageDraw
from scipy import signal, ndimage
M = n.M
L, U, C, Rg, W, Yg = n.lower_neck(), n.upper_neck(), n.stem_cap(), n.nf.ring(), n.nf.top3(), n.yoga()
fixed = L + U + C + Rg + W + Yg
RES = 0.2; Y0, Y1, Z0, Z1 = 2.0, 56.0, 14.0, 160.0; ny, nz = int((Y1 - Y0)/RES), int((Z1 - Z0)/RES)
def obstacle(half_w):
    s = fixed ^ M.cube([2*half_w, 400, 400], True).translate([0, 0, 100])
    cs = s.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], dtype=float)).project()
    im = Image.new('L', (ny, nz), 0); d = ImageDraw.Draw(im)
    polys = cs.to_polygons()
    # outer rings anticlockwise (fill), holes clockwise (erase): draw by signed area, big first
    def area(p): return 0.5*sum(p[i][0]*p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0]*p[i][1] for i in range(len(p)))
    for p in sorted(polys, key=lambda p: -abs(area(p))):
        d.polygon([((y - Y0)/RES, (z - Z0)/RES) for y, z in p], fill=255 if area(p) > 0 else 0)
    return np.array(im) > 0                                                              # [z, y]
def plan(size, grow, lams=np.arange(-12, 46, 1.0), show=None):
    th, w, ln = size; ob = obstacle(w/2 + grow).astype(np.float32); free = []
    for lam in lams:
        k = int(math.ceil((ln + th + 2)/RES)) | 1; c = k//2; yy, zz = np.meshgrid((np.arange(k) - c)*RES, (np.arange(k) - c)*RES)
        a = math.radians(lam)                                                            # lean: the top end is forward (smaller Y)
        u = yy*math.cos(a) + zz*math.sin(a); v = -yy*math.sin(a) + zz*math.cos(a)        # across the plug, along the plug
        rod = ((np.abs(u) <= th/2 + grow) & (np.abs(v) <= ln/2 + grow)).astype(np.float32)
        hit = signal.fftconvolve(ob, rod[::-1, ::-1], mode='same') > 0.5
        free.append(~hit)
    free = np.array(free)                                                                # [lam, z, y] = centre positions where the plug fits
    lab, _ = ndimage.label(free)
    zc = lambda z: int((z - Z0)/RES); yc = lambda y: int((y - Y0)/RES)
    start = set(np.unique(lab[:, zc(20):zc(30), yc(30):yc(48)])) - {0}
    goal = set(np.unique(lab[:, zc(134):zc(150), yc(4):yc(40)])) - {0}
    ok = bool(start & goal)
    res = dict(size=size, grow=grow, passes=ok)
    if ok:
        k = list(start & goal)[0]; reg = lab == k
        # tightest spot: the lean it must take while its centre passes each height, and how much room in Y there is at that height
        rooms = []
        for z in np.arange(40, 132, 2.0):
            sl = reg[:, zc(z), :]; rooms.append((z, int(sl.any(axis=1).sum()), round(float(sl.sum(axis=0).astype(bool).sum()*RES), 1), [float(lams[i]) for i in np.where(sl.any(axis=1))[0][[0, -1]]] if sl.any() else None))
        res['tightest'] = min(rooms, key=lambda r: (r[2], r[1])); res['rooms'] = rooms
    if show:
        im = Image.fromarray((ob[::-1] > 0).astype(np.uint8)*120 + 30).resize((ny*2, nz*2)); im.save(show)
    return res
if __name__ == '__main__':
    for name, grow in (('small', 0.0), ('small', 0.3), ('small', 0.5), ('usb_a', 0.0), ('usb_a', 0.3)):
        r = plan(n.NF['plugs'][name], grow, show='/tmp/ob_%s.png' % name if grow == 0 else None)
        print(name, 'grown', grow, 'PASSES' if r['passes'] else 'BLOCKED', r.get('tightest'))
