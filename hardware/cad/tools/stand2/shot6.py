import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    open('/tmp/stand2_test.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/stand2_test.html');await pg.wait_for_timeout(3000)
        await pg.click('#explode');await pg.wait_for_timeout(2500)
        await pg.screenshot(path='/tmp/s6_explode.png')
        await pg.click('#explode');await pg.wait_for_timeout(2500)
        await pg.screenshot(path='/tmp/s6_together.png')
        pg2=await b.new_page(viewport=dict(width=390,height=844));pg2.on('pageerror',lambda e:errs.append(str(e)))
        await pg2.goto('file:///tmp/stand2_test.html');await pg2.wait_for_timeout(3000)
        await pg2.click('#explode');await pg2.wait_for_timeout(2500);await pg2.screenshot(path='/tmp/s6_phone.png')
        print('errors', errs);await b.close()
asyncio.run(main())
