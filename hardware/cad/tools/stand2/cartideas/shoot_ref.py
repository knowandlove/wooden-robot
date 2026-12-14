# A clean reference picture of the robot's head and neck on the bare Yoga (slim cap), for the concept-render model.
import asyncio
from playwright.async_api import async_playwright
JS = """
SETS[5]={drop:DR,on:['cap']};__setIdea(5);
scene.background=new T.Color(0xe7e3dc);desk.material.color.set(0xd6d1c8);
M.frame.color.set(0xd9cbae);M.alu.color.set(0xb4b7bd);
scene.children.filter(o=>o.isHemisphereLight).forEach(l=>l.intensity=.42);key.intensity=.55;fill.intensity=.22;rim.intensity=.3;back.intensity=.25;
__view(22,9,600,0,128,0,1024,1280);
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1100, height=1340)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file:///home/claude/robot/stand2/cartideas/scene.html'); await pg.wait_for_timeout(2500)
        await pg.evaluate(JS); await pg.wait_for_timeout(500)
        await pg.locator('canvas').screenshot(path='/home/claude/robot/stand2/cartideas/robot-reference.png'); print('errors', errs); await b.close()
asyncio.run(main())
