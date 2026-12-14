# Fit the old window's four edges in the upright photo and build a homography: window mm (0..156, 0..88) -> photo px.
from PIL import Image
import numpy as np, json
im = np.asarray(Image.open('/tmp/face/upright.jpg').convert('RGB')).astype(float)
L = im.mean(2); R, B = im[..., 0], im[..., 2]
wood = lambda y, x: L[y, x] > 120 and R[y, x] - B[y, x] > 25
def edge_scan(fixed, rng, start, step, horizontal):
    pts = []
    for f in rng:
        i = start
        for _ in range(200):
            y, x = (f, i) if horizontal else (i, f)
            if not wood(y, x): break
            i += step
        else: continue
        pts.append((f, i - step*0.5))
    return np.array(pts)
top = edge_scan(None, range(480, 1560, 8), 860, +1, False)      # (x, y)
bot = edge_scan(None, range(480, 1560, 8), 1610, -1, False)
lef = edge_scan(None, range(960, 1520, 8), 380, +1, True)        # (y, x)
rig = edge_scan(None, range(960, 1520, 8), 1660, -1, True)
def fit(pts):   # robust line fit: second coord = a*first + b
    a, b = np.polyfit(pts[:, 0], pts[:, 1], 1)
    res = pts[:, 1] - (a*pts[:, 0] + b); keep = np.abs(res) < 2.5*np.median(np.abs(res)) + 0.5
    a, b = np.polyfit(pts[keep, 0], pts[keep, 1], 1); res = pts[keep, 1] - (a*pts[keep, 0] + b)
    return a, b, keep.sum(), len(pts), np.abs(res).max()
lt, lb, ll, lr = fit(top), fit(bot), fit(lef), fit(rig)
for n, f in zip(('top', 'bottom', 'left', 'right'), (lt, lb, ll, lr)): print(f'{n:6s} slope {f[0]:+.4f} kept {f[2]}/{f[3]} max resid {f[4]:.2f}px')
def inter(h, v):   # h: y = a x + b ; v: x = c y + d
    a, b = h[:2]; c, d = v[:2]; y = (a*d + b)/(1 - a*c); return np.array([c*y + d, y])
C = np.array([inter(lt, ll), inter(lt, lr), inter(lb, lr), inter(lb, ll)])
print('corners px', C.round(1).tolist())
src = np.array([[0, 0], [156, 0], [156, 88], [0, 88]], float)
A = []
for (u, v), (x, y) in zip(src, C):
    A += [[u, v, 1, 0, 0, 0, -x*u, -x*v, -x], [0, 0, 0, u, v, 1, -y*u, -y*v, -y]]
H = np.linalg.svd(np.array(A))[2][-1].reshape(3, 3); H /= H[2, 2]
json.dump({'H': H.tolist(), 'corners': C.tolist()}, open('/tmp/face/H.json', 'w'))
w_top, w_bot = np.linalg.norm(C[1] - C[0]), np.linalg.norm(C[2] - C[3]); h_l, h_r = np.linalg.norm(C[3] - C[0]), np.linalg.norm(C[2] - C[1])
print(f'px/mm  top {w_top/156:.3f} bottom {w_bot/156:.3f} left {h_l/88:.3f} right {h_r/88:.3f}')
