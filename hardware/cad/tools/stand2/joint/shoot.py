import asyncio, json, math
from playwright.async_api import async_playwright
def rim(r, deg, y): a = math.radians(deg); return [r*math.sin(a), y, r*math.cos(a)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1200, height=900)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('file:///tmp/cj/scene.html'); await pg.wait_for_timeout(1500)
        out = {}
        await pg.evaluate("__view('exploded',32,13,430,128,0,false,58,1200,900)"); await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/cj/exploded.png')
        out['exploded'] = await pg.evaluate("p=>__proj(p)", {
            'ring': rim(52, 108, 183.3), 'neck': rim(31, 104, 145.0), 'base': rim(44, 108, 93.2), 'collar': rim(64.5, 104, 73.0)})
        await pg.set_viewport_size(dict(width=1200, height=560))
        await pg.evaluate("__section(6,66,67,95,1200,560)"); await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/cj/cut.png')
        out['cut'] = await pg.evaluate("p=>__proj(p)", {'lip': [41.0, 80.85, -0.5], 'ring_t': [48.3, 78.2, -0.5], 'foot_t': [37.0, 77.5, -0.5],
                                                        'base_t': [33.0, 75.0, -0.5], 'collar_t': [55.0, 72.7, -0.5], 'neck_t': [20.0, 86.0, -0.5]})
        json.dump(out, open('/tmp/cj/pts.json', 'w')); print('errors', errs); await b.close()
asyncio.run(main())
