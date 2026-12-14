from PIL import Image
import numpy as np, json
im = np.asarray(Image.open('/tmp/face/upright.jpg').convert('RGB')).astype(float)
L = im.mean(2); Bm = im[..., 2] - im[..., 0]
H = np.array(json.load(open('/tmp/face/H.json'))['H'])
def px(u, v):
    p = H @ [u, v, 1]; x, y = p[:2]/p[2]
    xi, yi = int(round(x)), int(round(y)); return L[yi-1:yi+2, xi-1:xi+2].mean(), Bm[yi-1:yi+2, xi-1:xi+2].mean()
def show(name, pts):
    print(name)
    for label, path in pts:
        row = [px(u, v) for u, v in path]
        print(f'  {label:>8s} ' + ' '.join(f'{l:3.0f}/{b:+3.0f}' for l, b in row))
d = np.arange(0, 7.01, 0.5)   # mm inward from 1 mm outside the old edge
print('columns = mm in from the old window edge: ' + ' '.join(f'{x-1:5.1f}  ' for x in d))
show('BOTTOM (L/blue)', [(f'u={u}', [(u, 89 - k) for k in d]) for u in (10, 25, 40, 60, 76, 95, 110, 125, 140, 150)])
show('RIGHT (L/blue)', [(f'v={v}', [(157 - k, v) for k in d]) for v in (6, 15, 25, 35, 45, 55, 65, 75, 84)])
show('TOP (L/blue)', [(f'u={u}', [(u, -1 + k) for k in d]) for u in (20, 60, 100, 140)])
show('LEFT (L/blue)', [(f'v={v}', [(-1 + k, v) for k in d]) for v in (15, 45, 75)])
