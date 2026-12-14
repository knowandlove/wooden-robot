import asyncio, json
from playwright.async_api import async_playwright
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:[.5,.34,700],","const CAMS={plate:[.62,.2,300],collar:[.5,.34,700],"),
                ("if(S.v==='collar'){","if(S.v==='plate'){tTgt.set(0,Mt.YO+4,24)}else if(S.v==='collar'){"),
                ("G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO);","G.rotation.x=-Mt.th;G.position.set(0,Mt.YO,Mt.ZO);window.__cam=cam;window.__G=G;")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    open('/tmp/plate_test.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1400,height=900),device_scale_factor=1);errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/plate_test.html');await pg.wait_for_timeout(3000)
        await pg.evaluate("__set('plate',{lift:true})");await pg.wait_for_timeout(1200)
        pts=await pg.evaluate("""() => { const T=window.THREE, cam=window.__cam, G=window.__G; G.updateMatrixWorld(true);
          const cv=document.querySelector('#view canvas'), W=cv.clientWidth, H=cv.clientHeight;
          const pr=v=>{const p=v.project(cam);return [(p.x+1)/2*W,(1-p.y)/2*H]};
          const f=(u,v,w)=>pr(G.localToWorld(new T.Vector3(u,v,w)));
          return {entry:f(0,15.5,-12.9), rest:f(0,8.5,-12.9), shelf:f(0,-0.8,-6.0), foot:pr(new T.Vector3(0,75.0,43.6)), screen:f(-60,60+40,0), W:W, H:H} }""")
        await pg.locator('#view').screenshot(path='/tmp/plate_raw.png')
        print(json.dumps(pts)); print('errors', errs); await b.close()
asyncio.run(main())
