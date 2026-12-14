import asyncio, json
from playwright.async_api import async_playwright
PTS = """() => { const T=window.THREE, cam=window.__cam, G=window.__G; G.updateMatrixWorld(true);
  const cv=document.querySelector('#view canvas'), W=cv.clientWidth, H=cv.clientHeight;
  const pr=v=>{const p=v.project(cam);return [(p.x+1)/2*W,(1-p.y)/2*H]};
  const N=(u,v,w)=>pr(G.localToWorld(new T.Vector3(u,v,w)));
  return {leg:N(0,132.5,-16.8), knob:N(0,138.1,-41.5), shelf:N(28,141.1,-50), cam:N(-30,170,-58), W, H}; }"""
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:","const CAMS={mlo:[2.95,-.3,190],collar:"),
                ("if(S.v==='collar'){","if(S.v==='mlo'){tTgt.set(0,226,-24)}else if(S.v==='collar'){"),
                ("Gi.position.y=S.liftT*60;","window.__cam=cam;window.__G=G;Gi.position.y=S.liftT*60;"),
                ("cables.visible=S.liftT<.02&&!up&&Math.abs(TURNS.a)<.5;","cables.visible=false;")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    open('/tmp/s10.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1360,height=860));errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s10.html');await pg.wait_for_timeout(3000)
        await pg.evaluate("__set('mlo')");await pg.wait_for_timeout(1200)
        pts=await pg.evaluate(PTS); await pg.locator('#view').screenshot(path='/tmp/s10_raw.png')
        json.dump(pts,open('/tmp/s10_pts.json','w')); print(json.dumps(pts)); print('errors',errs); await b.close()
asyncio.run(main())
