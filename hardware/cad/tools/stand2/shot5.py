import asyncio
from playwright.async_api import async_playwright
SHOTS = [('front', {}, 'f'), ('cam', {}, 'c'), ('cam', {'xray': True}, 'cx'), ('back', {}, 'b'), ('neck', {}, 'n')]
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    open('/tmp/stand2_test.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/stand2_test.html');await pg.wait_for_timeout(3000)
        for v,o,n in SHOTS:
            o2 = dict(xray=False, lift=False); o2.update(o)
            await pg.evaluate(f"__set('{v}',{str(o2).replace('False','false').replace('True','true')})");await pg.wait_for_timeout(500)
            await pg.screenshot(path=f'/tmp/s5_{n}.png')
        print('errors', errs);await b.close()
asyncio.run(main())
