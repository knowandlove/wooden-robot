import asyncio, json
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/pill-slice/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2000); out = {}
        for k, cam in (('exploded', (32, 24, 255, 0, 32, 74, 800, 640)), ('built', (30, 13, 215, 0, 27, 70, 800, 640))):
            await pg.evaluate(f"__setMode('{k}')"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png')
            out[k] = await pg.evaluate("o=>__proj(o)", {'frame': [-20, 46, 66], 'slat': [-34, 12, 88], 'cap': [30, 77, 62], 'foot': [30, 5.5, 63.5], 'reveal': [26, 50.8, 63.6], 'glow': [2, 30, 67], 'post': [-14, 24, 67.5], 'nub': [6, 6, 70]})
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
