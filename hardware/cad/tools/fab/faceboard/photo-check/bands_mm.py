# Band widths in true mm (through the homography): picture edge position vs the old window edge.
from PIL import Image
import numpy as np, json
im = np.asarray(Image.open('/tmp/face/upright.jpg').convert('RGB')).astype(float)
L = im.mean(2); Bm = im[..., 2] - im[..., 0]
H = np.array(json.load(open('/tmp/face/H.json'))['H']); Hi = np.linalg.inv(H)
def to_mm(x, y):
    p = Hi @ [x, y, 1]; return p[:2]/p[2]
def to_px(u, v):
    p = H @ [u, v, 1]; return p[:2]/p[2]
def picture_edge(u0, v0, du, dv, n=80):
    # walk from the old window edge inward (mm steps of 0.1); first point where the photo is clearly lit
    samples = []
    for k in range(n):
        u, v = u0 + du*k*0.1, v0 + dv*k*0.1
        x, y = to_px(u, v); samples.append((k*0.1, L[int(round(y)), int(round(x))], Bm[int(round(y)), int(round(x))]))
    s = np.array(samples)
    i0 = next((i for i in range(len(s)) if s[i, 1] < 70), None)      # left the wood
    if i0 is None or i0 > 25: return None
    floor = s[i0:i0 + 20, 1].min(); pic = np.median(s[-15:, 1])
    if pic - floor < 30: return None
    thr = floor + 0.5*(pic - floor)
    for i in range(i0, len(s)):
        if s[i, 1] > thr: return s[i, 0]
    return None
res = {}
res['right'] = [(v, picture_edge(156.5, v, -1, 0)) for v in np.arange(4, 84, 2)]
res['bottom'] = [(u, picture_edge(u, 88.5, 0, -1)) for u in np.arange(4, 152, 2)]
res['left'] = [(v, picture_edge(-0.5, v, 1, 0)) for v in np.arange(4, 84, 2)]
res['top'] = [(u, picture_edge(u, -0.5, 0, 1)) for u in np.arange(4, 152, 2)]
for k, v in res.items():
    d = np.array([w for _, w in v if w is not None]) - 0.5
    print(f'{k:6s} n={len(d):2d}  median {np.median(d):.2f} mm   p10 {np.percentile(d,10):.2f}  p90 {np.percentile(d,90):.2f}')
    print('      ', ' '.join(f'{p:.0f}:{w-0.5:.1f}' for p, w in v if w is not None))
