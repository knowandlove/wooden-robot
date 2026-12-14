import asyncio, json, math
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/neck-motor-test/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500); out = {}
        m = json.load(open(D + 'kit.json'))['meta']; fl, zh = m['floor'], m['zh']; tail, back = m['tail'], m['back']
        # world: x = X, y = up, z = -Y (so the front is +z and the back, where the plug is, is -z)
        r = m['pcd_r']; sx, sz = -34, -14                                                              # where setMode('parts') puts the stand
        shots = (('parts', (28, 38, 208, 0, 3, -9, 800, 560), dict(stand=[sx + 14.2, 19.2, sz - 6], notch=[sx, 1.0, sz + 15.78 - 1.5], pointer=[34 + 9, 3.0, -4], arm=[34, 3.0, 30])),
                 ('explode', (38, 14, 372, 0, 50, -10, 800, 940), dict(stand=[14.2, 12, 5], servo=[12.35, 26 + fl + 14, 6], horn=[10, 40 + zh - 1.3, 0], ctr=[2.75, 52 + zh + 1, 0], pointer=[11, 62 + zh + 4.4, 0], bolts=[r + 2.75, 78 + zh + 4.9, -r], screws=[10.25 + 1.9, -24 + fl - 3.5, -8.3], shaft=[2.9, 26 + fl + 36, 0])),
                 ('under', (180, -58, 176, 0, 0, -15, 800, 560), dict(chan=[10.25, 0, -19], head=[10.25, 1.4, -29.0], front=[0, 0, 15.78], skin=[-10.25, 2.8, -16.0], idler=[0, 0, 0])),
                 ('back', (202, 15, 176, 0, 18, -22, 800, 560), dict(plug=[-4.5, fl + 4.2, -(tail + 4.2)], lintel=[-5, m['slot_top'] + 2, -back], wall=[-12, fl + 3, -back], motor=[4, fl + 24, -tail], pointer=[0, zh + 5.9, 0])))
        for k, cam, pts in shots:
            await pg.evaluate(f"__setMode('{k}')"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png'); out[k] = await pg.evaluate("o=>__proj(o)", pts)
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
