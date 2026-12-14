import asyncio
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    open('/tmp/stand2_test.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1200,height=760));errs=[]
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/stand2_test.html');await pg.wait_for_timeout(2500)
        for name,js in(('front',"__set('front')"),('side',"__set('side')"),('back',"__set('back')"),('neck',"__set('neck')"),
                       ('lift',"__set('neck',{lift:true})"),('xray',"__set('side',{xray:true,lift:false})"),('cam',"__set('cam',{xray:false})")):
            await pg.evaluate(js);await pg.wait_for_timeout(1200);await pg.screenshot(path=f'/tmp/s2_{name}.png')
        print('errors',errs);await b.close()
asyncio.run(main())
