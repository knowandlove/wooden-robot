import asyncio, json, math
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/neck-foot/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500); out = {}
        m = json.load(open(D + '../foot.json'))['meta']; zn = m['zn']
        shots = (('parts', (24, 34, 330, 0, 4, 0, 800, 600), dict(ring=[-58 + 50, 5.5, 14], foot=[62 + 44, 9, 6], lug=[62 + 47.7*math.cos(math.radians(45)), 5, 47.7*math.sin(math.radians(45))], flange=[62 + 49.5*math.cos(math.radians(100)), 1, 49.5*math.sin(math.radians(100))])),
                 ('open', (24, 30, 400, 0, 62, zn + 6, 800, 600), dict(ring=[50*math.sin(math.radians(60)), 56.68 + 26 + 4, zn + 50*math.cos(math.radians(60))], thread=[43.9*math.sin(math.radians(20)), 60, zn + 43.9*math.cos(math.radians(20))])))
        for k, cam, pts in shots:
            await pg.evaluate(f"__setMode('{k}')"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png'); out[k] = await pg.evaluate("o=>__proj(o)", pts)
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
