import asyncio, json, sys, math
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/blend/'
MAIN = (27, 13, 740, 0, 132, -12, 640, 600)            # az, el, dist, target x y z, w, h: the same camera for all three
TOP = (150, 0, -2, 640, 430)                          # half-width in mm, centre x z, w, h: straight down, same scale for all three
CLOSE = (24, 17, 430, 0, 50, 6, 960, 560)
BACK = (156, 15, 470, 0, 52, -20, 960, 560)
SHOTS = [a for a in sys.argv[1:]] or ['main', 'top']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500)
        meta = json.load(open(D + 'blend.json'))['meta']; out = {}
        for k in ('now', 'A', 'B'):
            W_, D_ = (130.0, 130.0) if k == 'now' else (meta[k]['W'], meta[k]['D']); zc = 0.0 if k == 'now' else meta['zc']
            base = meta['base_now'] if k == 'now' else meta['y_top']; zn = 0.0 if k == 'now' else meta['zn']
            if 'main' in SHOTS:
                await pg.evaluate(f"__setMode('{k}',{'false' if k == 'now' else 'true'},true)")
                await pg.evaluate(f"__view({','.join(map(str, MAIN))})"); await pg.wait_for_timeout(400)
                await pg.locator('canvas').screenshot(path=D + f'main_{k}.png')
                r_ = 65.0 if k == 'now' else min(meta[k]['r'], W_/2); hx, hz = W_/2 - r_, D_/2 - r_; ring = []
                for cx_, cz_, a0 in ((hx, hz, 0), (-hx, hz, 90), (-hx, -hz, 180), (hx, -hz, 270)):
                    ring += [[cx_ + r_*math.cos(math.radians(a0 + t_)), zc + cz_ + r_*math.sin(math.radians(a0 + t_))] for t_ in range(0, 91, 3)]
                out[f'main_{k}'] = await pg.evaluate("o=>__proj(o)", {'cart': [0, meta['cart_top'] - 12, meta['well'][1] + 0.5] if k != 'now' else [0, 63, 84]})
                lm = await pg.evaluate("a=>__leftmost(a[0],a[1])", [ring, base]); out[f'main_{k}']['b0'], out[f'main_{k}']['b1'] = lm[0], lm[1]
                out[f'bounds_{k}'] = await pg.evaluate("__bounds()")
            if 'close' in SHOTS and k != 'now':
                for tag, glow, cam_ in (('close', 'true', CLOSE), ('off', 'false', CLOSE), ('back', 'true', BACK)):
                    await pg.evaluate(f"__setMode('{k}',{glow},true)"); await pg.evaluate(f"__view({','.join(map(str, cam_))})"); await pg.wait_for_timeout(400)
                    await pg.locator('canvas').screenshot(path=D + f'{tag}_{k}.png')
            if 'top' in SHOTS:
                await pg.evaluate(f"__setMode('{k}',{'false' if k == 'now' else 'true'},false)")
                await pg.evaluate(f"__top({','.join(map(str, TOP))})"); await pg.wait_for_timeout(400)
                await pg.locator('canvas').screenshot(path=D + f'top_{k}.png')
                out[f'top_{k}'] = await pg.evaluate("o=>__proj(o)", {'l': [-W_/2, 0, zc], 'r': [W_/2, 0, zc], 'f': [0, 0, zc + D_/2], 'b': [0, 0, zc - D_/2],
                                                                    'c': [0, 0, zc], 'neck': [0, 0, zn], 'h0': [-99, 0, zn - 85], 'h1': [99, 0, zn + 42]})
        old = {}
        try: old = json.load(open(D + 'pts.json'))
        except Exception: pass
        old.update(out); json.dump(old, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
