import asyncio, json, math
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/motor/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(3000)
        m = json.load(open(D + 'motor.json'))['meta']; zn = m['zn']; out = {}
        FRONT = (27, 13, 760, 0, 138, -12, 800, 640); NEAR = (27, 12, 430, 0, 92, -26, 800, 640); BACK = (154, 15, 700, 0, 122, -34, 800, 640); XR = (142, 22, 400, 0, 74, -46, 800, 640)
        pts = dict(seam=[31*math.sin(math.radians(27)), m['seam'] - 0.3, zn + 31*math.cos(math.radians(27))], ring=[52*math.sin(math.radians(60)), m['y_ring'] - 2, zn + 52*math.cos(math.radians(60))],
                   lower=[31*math.sin(math.radians(40)), 76, zn + 31*math.cos(math.radians(40))], cart=[0, 80, 76])
        ptsb = dict(spine=[8, 78, zn - 36.5], seam=[-31*math.sin(math.radians(30)), m['seam'] - 0.3, zn - 31*math.cos(math.radians(30))], ring=[-46, m['y_ring'] - 2, zn - 24], bay=[0, 26, -97])
        ptsx = dict(servo=[13, 74, zn - 20], horn=[0, m['y_horn'] - 1, zn - 6], cable=[22.5, 60, zn - 20], seam=[20, m['seam'] - 0.3, zn - 24], yoga=[30, 44, -58], drop=[18, 36, zn - 33])
        for k, mode, cam, pp in (('front', '0,false', FRONT, pts), ('turned', '50,false', NEAR, pts), ('back', '0,false', BACK, ptsb), ('xray', '0,true', XR, ptsx)):
            await pg.evaluate(f"__setMode({mode})"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(500)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png'); out[k] = await pg.evaluate("o=>__proj(o)", pp)
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
