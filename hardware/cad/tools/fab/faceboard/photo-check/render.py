# Before / after from Jason's own photo: fill the strip the new board covers with wood copied from just outside it.
from PIL import Image, ImageDraw, ImageFont
import numpy as np, json, sys
INS = dict(l=4.5, r=4.5, t=5.5, b=5.5)          # new window inset from the old window edges (mm)
img = Image.open('/tmp/face/upright.jpg').convert('RGB'); A = np.asarray(img).astype(float)
H = np.array(json.load(open('/tmp/face/H.json'))['H']); Hi = np.linalg.inv(H)
def sdf_rr(u, v, u0, v0, u1, v1, r):
    cx, cy, hx, hy = (u0 + u1)/2, (v0 + v1)/2, (u1 - u0)/2, (v1 - v0)/2
    qx, qy = np.abs(u - cx) - (hx - r), np.abs(v - cy) - (hy - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
def sample(img_arr, x, y):   # bilinear
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    g = lambda yy, xx: img_arr[np.clip(yy, 0, img_arr.shape[0] - 1), np.clip(xx, 0, img_arr.shape[1] - 1)]
    return (g(y0, x0)*(1 - fx)*(1 - fy) + g(y0, x0 + 1)*fx*(1 - fy) + g(y0 + 1, x0)*(1 - fx)*fy + g(y0 + 1, x0 + 1)*fx*fy)
Y0, Y1, X0, X1 = 820, 1660, 330, 1720
ys, xs = np.mgrid[Y0:Y1, X0:X1].astype(float)
P = np.stack([xs, ys, np.ones_like(xs)], -1) @ Hi.T; u, v = P[..., 0]/P[..., 2], P[..., 1]/P[..., 2]
nu0, nu1, nv0, nv1 = INS['l'], 156 - INS['r'], INS['t'], 88 - INS['b']
d_new = sdf_rr(u, v, nu0, nv0, nu1, nv1, 4.0)
d_old = sdf_rr(u, v, 0, 0, 156, 88, 4.0)
cover = (d_new > 0) & (d_old < 1.6)
# fill: smooth wood colour from the wood around it (normalized blur), so nothing is copied from odd places
import cv2
Rr, Gg, Bb = A[Y0:Y1, X0:X1, 0], A[Y0:Y1, X0:X1, 1], A[Y0:Y1, X0:X1, 2]
d_frame = sdf_rr(u, v, -21, -26.5, 177, 114.5, 16.0)
woodm = ((d_old > 1.8) & (d_frame < -1.0) & (Rr - Gg < 32) & (A[Y0:Y1, X0:X1].mean(2) > 110)).astype(np.float32)
num = np.stack([cv2.GaussianBlur((A[Y0:Y1, X0:X1, c]*woodm).astype(np.float32), (0, 0), 22) for c in range(3)], -1)
den = cv2.GaussianBlur(woodm, (0, 0), 22)[..., None]
field = num/np.maximum(den, 1e-4)
rng = np.random.default_rng(1); grain = cv2.GaussianBlur(rng.normal(0, 6, (Y1 - Y0, X1 - X0)).astype(np.float32), (0, 0), 1.2)[..., None]
src = field + grain
out = A.copy(); reg = out[Y0:Y1, X0:X1]
reg[cover] = src[cover]
# laser-cut edge of the new window: thin dark line, soft on the wood side
edge = (d_new > -0.12) & (d_new < 0.7)
k = np.clip((d_new - 0.0)/0.7, 0, 1)[..., None]
dark = np.array([46, 32, 22], float)
reg[edge] = (reg*(k) + dark*(1 - k))[edge]
after = Image.fromarray(out.clip(0, 255).astype(np.uint8))
# --- layout: full frame side by side + bottom-right corner zoom
crop = (215, 640, 1835, 1830)
def panel(im, w): c = im.crop(crop); return c.resize((w, int(w*c.height/c.width)), Image.LANCZOS)
def zoom(im, w):
    a = H @ [118, 62, 1]; b = H @ [166, 96, 1]; a, b = a[:2]/a[2], b[:2]/b[2]
    c = im.crop((int(a[0]), int(a[1]), int(b[0]), int(b[1]))); return c.resize((w, int(w*c.height/c.width)), Image.LANCZOS)
F = '/usr/share/fonts/opentype/inter/'; fb, fr = ImageFont.truetype(F + 'Inter-SemiBold.otf', 30), ImageFont.truetype(F + 'Inter-Regular.otf', 22)
W = 760; p0, p1 = panel(img, W), panel(after, W); z0, z1 = zoom(img, W), zoom(after, W)
gap, top = 28, 70
sheet = Image.new('RGB', (2*W + 3*gap, top + p0.height + 62 + z0.height + 70), (250, 248, 244)); d = ImageDraw.Draw(sheet)
for i, (p, z, t) in enumerate(((p0, z0, 'Now'), (p1, z1, 'With the new board'))):
    x = gap + i*(W + gap); d.text((x, 22), t, font=fb, fill=(30, 30, 32))
    sheet.paste(p, (x, top)); d.text((x, top + p.height + 18), 'Bottom-right corner, close up', font=fr, fill=(95, 95, 100))
    sheet.paste(z, (x, top + p.height + 52))
d.text((gap, sheet.height - 44), 'Simulated on your photo. The new wood also covers the scratches; this preview still shows the old wood.', font=fr, fill=(95, 95, 100))
sheet.save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/face/before-after.png'); print(sheet.size)
