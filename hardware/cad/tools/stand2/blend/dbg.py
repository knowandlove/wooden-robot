import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1000, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e))); pg.on('console', lambda m: errs.append(m.type + ' ' + m.text))
        await pg.goto('file:///home/claude/robot/stand2/blend/scene.html'); await pg.wait_for_timeout(2500)
        print('\n'.join(errs)[:3000]); print(await pg.evaluate("typeof window.__setMode"))
        await b.close()
asyncio.run(main())
