import asyncio, json
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/head/'
FRONT = (25, 10, 580, 0, 146, -14, 640, 560); BACKV = (153, 12, 580, 0, 146, -34, 640, 560); SIDE = (122, 10, 560, 0, 168, -78, 1280, 600)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500)
        for k in ('real', 'explode'):
            for tag, cam_ in (('front', FRONT), ('rear', BACKV), ('side', SIDE)):
                await pg.evaluate(f"__setHead('{k}',0)"); await pg.evaluate("__only(%s)" % ('true' if k == 'explode' else 'false')); await pg.evaluate(f"__view({','.join(map(str, cam_))})"); await pg.wait_for_timeout(350)
                await pg.locator('canvas').screenshot(path=D + f'{tag}_{k}.png')
        info = await pg.evaluate("({ring:__ring,back:__back,bare:__bare})"); json.dump(info, open(D + 'info.json', 'w')); print(info, 'errors', errs); await b.close()
asyncio.run(main())
