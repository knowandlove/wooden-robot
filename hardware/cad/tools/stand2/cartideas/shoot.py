import asyncio, json
from playwright.async_api import async_playwright
MAIN = (24, 8, 650, 64, 136, 0, 800, 600)            # az, el, dist, target x y z, w, h: the same camera for every idea
BACK = (150, 14, 430, 40, 0, -30, 300, 256)          # from behind; target y is set per idea
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=900, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('file:///home/claude/robot/stand2/cartideas/scene.html'); await pg.wait_for_timeout(2500)
        meta = json.load(open('/home/claude/robot/stand2/cartideas/ideas.json'))['meta']; out = {}
        for k in (0, 1, 2, 3, 4):
            drop = 0 if k < 2 else meta['drop']; base = meta['base_now'] if k < 2 else meta['base_slim']
            await pg.evaluate(f"__setIdea({k})"); await pg.evaluate(f"__view({','.join(map(str, MAIN))})"); await pg.wait_for_timeout(350)
            await pg.locator('canvas').screenshot(path=f'/home/claude/robot/stand2/cartideas/main{k}.png')
            out[f'main{k}'] = await pg.evaluate("o=>__proj(o)", {'b0': [-84, 0, 20], 'b1': [-84, base, 20], 'top': [0, 285.5 - drop, -20], 'floor': [0, 0, 65]})
            CALL = {0: ('w', [0, 63, 84]), 1: ('w', [0, 63, 84]), 2: ('l', [62, 154, -19]), 3: ('l', [106, 70.5, -16]), 4: ('w', [126, 64, 45])}[k]
            out[f'main{k}']['c'] = (await pg.evaluate("o=>__proj(o)" if CALL[0] == 'w' else "o=>__projL(o)", {'c': CALL[1]}))['c']
            if k in (2, 3):
                v = list(BACK); v[4] = 222 - drop if k == 2 else 180 - drop
                await pg.evaluate(f"__view({','.join(map(str, v))})"); await pg.wait_for_timeout(350)
                await pg.locator('canvas').screenshot(path=f'/home/claude/robot/stand2/cartideas/back{k}.png')
        json.dump(out, open('/home/claude/robot/stand2/cartideas/pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
