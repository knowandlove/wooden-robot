import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:","const CAMS={hc1:[.55,.16,250],hc2:[2.55,.25,260],collar:"),
                ("if(S.v==='collar'){","if(S.v==='hc1'||S.v==='hc2'){tTgt.set(0,Mt.YO+152,-14)}else if(S.v==='collar'){")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    open('/tmp/s12.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=900,height=900));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s12.html');await pg.wait_for_timeout(3000)
        await pg.evaluate("__pickIdea('B')");await pg.wait_for_timeout(800)
        await pg.evaluate("__set('hc1')");await pg.wait_for_timeout(1200);await pg.locator('#view').screenshot(path='/tmp/s12_front.png')
        await pg.click('#xray');await pg.wait_for_timeout(1200);await pg.locator('#view').screenshot(path='/tmp/s12_xray.png')
        await pg.evaluate("__set('hc2')");await pg.wait_for_timeout(1200);await pg.locator('#view').screenshot(path='/tmp/s12_xray_back.png')
        await pg.click('#xray');await pg.wait_for_timeout(600);await pg.evaluate("__set('front')");await pg.wait_for_timeout(1200)
        await pg.locator('#view').screenshot(path='/tmp/s12_whole.png')
        print('errors',errs);await b.close()
asyncio.run(main())
