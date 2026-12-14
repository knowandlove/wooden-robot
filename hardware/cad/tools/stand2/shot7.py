import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    open('/tmp/s7.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s7.html');await pg.wait_for_timeout(3000)
        await pg.screenshot(path='/tmp/s7_front.png')
        await pg.evaluate("document.getElementById('turn').value=45;document.getElementById('turn').dispatchEvent(new Event('input'))");await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/tmp/s7_turn45.png')
        await pg.evaluate("document.getElementById('turn').value=-90;document.getElementById('turn').dispatchEvent(new Event('input'))");await pg.wait_for_timeout(1500)
        await pg.evaluate("__set('top')");await pg.wait_for_timeout(800)
        await pg.screenshot(path='/tmp/s7_top_m90.png')
        await pg.evaluate("document.getElementById('turn').value=0;document.getElementById('turn').dispatchEvent(new Event('input'))");await pg.wait_for_timeout(1200)
        await pg.evaluate("__set('neck',{lift:true})");await pg.wait_for_timeout(800)
        await pg.screenshot(path='/tmp/s7_neck_lift.png')
        await pg.evaluate("__set('front',{lift:false})");await pg.click('#explode');await pg.wait_for_timeout(2500)
        await pg.screenshot(path='/tmp/s7_explode.png')
        print('errors', errs);await b.close()
asyncio.run(main())
