import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    open('/tmp/stand2_test.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/stand2_test.html');await pg.wait_for_timeout(2500)
        await pg.evaluate("__set('front',{lift:true})");await pg.wait_for_timeout(300)
        await pg.evaluate("(()=>{})()")
        await pg.screenshot(path='/tmp/s2_liftfront.png')
        print(errs);await b.close()
asyncio.run(main())
