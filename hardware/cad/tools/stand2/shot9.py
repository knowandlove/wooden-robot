import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:","const CAMS={mbk:[2.5,.35,330],collar:"),
                ("if(S.v==='collar'){","if(S.v==='mbk'){tTgt.set(0,Mt.YO+150,-8)}else if(S.v==='collar'){")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    open('/tmp/s9.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s9.html');await pg.wait_for_timeout(3000)
        await pg.screenshot(path='/tmp/s9_front.png')
        await pg.evaluate("__set('cam')");await pg.wait_for_timeout(900);await pg.screenshot(path='/tmp/s9_cam.png')
        await pg.evaluate("__set('mbk')");await pg.wait_for_timeout(900);await pg.screenshot(path='/tmp/s9_back.png')
        await pg.evaluate("__set('side')");await pg.wait_for_timeout(900);await pg.screenshot(path='/tmp/s9_side.png')
        print('errors',errs);await b.close()
asyncio.run(main())
