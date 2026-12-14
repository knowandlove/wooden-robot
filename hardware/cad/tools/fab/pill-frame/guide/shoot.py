import asyncio, json
from playwright.async_api import async_playwright
D = '/home/claude/robot/fab/pill-frame/guide/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500); out = {}
        meta = json.load(open(D + '../frame.json'))['meta']
        for k, mode, cam in (('print', 'false,false', (32, 30, 430, 0, 20, 0, 800, 600)), ('front', 'true,true', (30, 20, 430, 0, 24, 0, 800, 600)), ('back', 'true,true', (160, 18, 430, 0, 24, 0, 800, 600))):
            await pg.evaluate(f"__setMode({mode})"); await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(300)
            await pg.locator('canvas').screenshot(path=D + f'{k}.png')
            out[k] = await pg.evaluate("o=>__proj(o)", {'bay': [0, 30, -97], 'peg': [meta['pegs_xz'][1][0], 53, meta['pegs_xz'][1][1]], 'foot': [meta['feet_xz'][3][0], 2, meta['feet_xz'][3][1]], 'notch': [0, 6, -93], 'front': [0, 28, 96]})
        json.dump(out, open(D + 'pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
