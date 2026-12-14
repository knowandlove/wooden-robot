import asyncio, json
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/pill-top/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500); out = {}
        meta = json.load(open(D + '../top.json'))['meta']; pg_ = meta['pegs']; zn = meta['zn']; y0 = meta['y0']
        shots = (('exploded', '34,74,true', (34, 30, 560, 0, 62, 0, 800, 600), dict(peg=[pg_[1][0], y0 + 1, pg_[1][1]], hole=[pg_[1][0], y0 + 34, pg_[1][1]], up=[60, y0 + 79, 20], low=[66, y0 + 36.5, 10], neck=[0, y0 + 79, zn], slot=[0, y0 + 79, 74.6])),
                 ('built', '0,0,true', (30, 34, 470, 0, 30, 0, 800, 600), dict(neck=[0, y0 + 5.1, zn], slot=[0, y0 + 5.1, 74.6], edge=[-55, y0 + 2.5, 68], reveal=[30, y0 - 0.8, 90])))
        for k, mode, cam, pts in shots:
            await pg.evaluate(f"__setMode({mode})"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png'); out[k] = await pg.evaluate("o=>__proj(o)", pts)
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
