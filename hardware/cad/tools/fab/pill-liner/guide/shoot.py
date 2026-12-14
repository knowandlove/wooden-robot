import asyncio, json
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/pill-liner/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500); out = {}
        m = json.load(open(D + '../liner.json'))['meta']; zc = m['zc']
        # in 'parts' the top is upside down: world z of the slot becomes -zc, heights are measured from the desk
        shots = (('parts', (207, 27, 330, 0, 30, -zc + 14, 800, 600), dict(liner=[21.9, 56.68 + 16 - 34, -zc - 8.2], mag=[-11, 56.68 + 34 - 19.5, -zc], wedge=[-24.2, 56.68 + 16 - 50.2, -zc - 6], peg=[36.26, 5.1, -80.59])),
                 ('built', (26, 22, 400, 0, 52, 40, 800, 600), dict(cart=[20, 78, zc + 6.5], rim=[-21, 56.5, zc + 8.2])))
        for k, cam, pts in shots:
            await pg.evaluate(f"__setMode('{k}')"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png'); out[k] = await pg.evaluate("o=>__proj(o)", pts)
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
