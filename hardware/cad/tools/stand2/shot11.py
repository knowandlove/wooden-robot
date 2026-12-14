import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:","const CAMS={ideaw:[.42,.14,560],collar:"),
                ("if(S.v==='collar'){","if(S.v==='ideaw'){tTgt.set(0,Mt.YO+95,8)}else if(S.v==='collar'){")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    open('/tmp/s11.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1100,height=900));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s11.html');await pg.wait_for_timeout(3000)
        for k in 'FABC':
            await pg.evaluate(f"__pickIdea('{k}')");await pg.wait_for_timeout(900)
            await pg.evaluate("__set('ideaw')");await pg.wait_for_timeout(1200)
            await pg.locator('#view').screenshot(path=f'/tmp/s11_{k}_wide.png')
            await pg.evaluate("__set('cam')");await pg.wait_for_timeout(1200)
            await pg.locator('#view').screenshot(path=f'/tmp/s11_{k}_cam.png')
        await pg.evaluate("__pickIdea('B')");await pg.wait_for_timeout(600)
        await pg.click('#xray');await pg.wait_for_timeout(1200);await pg.locator('#view').screenshot(path='/tmp/s11_B_xray.png')
        await pg.evaluate("__pickIdea('C')");await pg.wait_for_timeout(600);await pg.evaluate("__set('back')");await pg.wait_for_timeout(1200)
        await pg.locator('#view').screenshot(path='/tmp/s11_C_xray_back.png')
        print('errors',errs);await b.close()
asyncio.run(main())
