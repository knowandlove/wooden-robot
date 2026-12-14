"""Two close-ups of the new screen-to-neck connection, with points for labels."""
import asyncio, json
from playwright.async_api import async_playwright
SET = """() => { const T=window.THREE, G=window.__G; G.updateMatrixWorld(true);
  window.__TB=G.localToWorld(new T.Vector3(0, 12+window.__LY, -18+window.__LZ)); window.__TN=new T.Vector3(0, 99, 14); }"""
PTS = """(which) => { const T=window.THREE, cam=window.__cam, G=window.__G; G.updateMatrixWorld(true);
  const cv=document.querySelector('#view canvas'), W=cv.clientWidth, H=cv.clientHeight;
  const pr=v=>{const p=v.project(cam);return [(p.x+1)/2*W,(1-p.y)/2*H]};
  const L=(u,v,w)=>pr(G.localToWorld(new T.Vector3(u,v+window.__LY,w+window.__LZ)));    // on the lifted screen
  const N=(u,v,w)=>pr(G.localToWorld(new T.Vector3(u,v,w)));                              // on the neck (frame-local)
  const Wd=(x,y,z)=>pr(new T.Vector3(x,y,z));
  if(which==='brk') return {screw:L(0,8.5,-22.1), lip:L(17.5,-1.6,-8.0), tongue:L(0,21,-22.1), magnet:L(15,5,-17.9), W, H};
  return {slot:N(0,13,-20.4), seat:N(0,-2.6,-20.3), magnet:N(15,5,-18.1), ring:Wd(36,81.9,30), dot:Wd(0,81.9,48.3), W, H}; }"""
async def main():
    html=open('index.html').read().replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','file:///tmp/node_modules/three/build/three.min.js')
    for a,b in [("const CAMS={collar:","const CAMS={brk:[2.42,.12,190],nk:[.52,.5,175],collar:"),
                ("if(S.v==='collar'){","if(S.v==='brk'){tTgt.copy(window.__TB)}else if(S.v==='nk'){tTgt.copy(window.__TN)}else if(S.v==='collar'){"),
                ("Gi.position.y=S.liftT*60;Gi.position.z=S.liftT*25;","Gi.position.y=S.liftT*window.__LY;Gi.position.z=S.liftT*window.__LZ;window.__cam=cam;window.__G=G;window.__Gi=Gi;")]:
        assert html.count(a)==1, a; html=html.replace(a,b)
    html=html.replace('<script>','<script>window.__LY=72;window.__LZ=34;',1)
    open('/tmp/s8.html','w').write(html)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1360,height=860),device_scale_factor=1);errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file:///tmp/s8.html');await pg.wait_for_timeout(3000)
        out={}
        await pg.evaluate(SET); await pg.evaluate("__set('brk',{lift:true})"); await pg.wait_for_timeout(1500)
        out['brk']=await pg.evaluate(PTS,'brk'); await pg.locator('#view').screenshot(path='/tmp/s8_brk.png')
        await pg.evaluate("window.__Gi.visible=false"); await pg.evaluate("__set('nk',{lift:true})"); await pg.wait_for_timeout(1500)
        out['nk']=await pg.evaluate(PTS,'nk'); await pg.locator('#view').screenshot(path='/tmp/s8_nk.png')
        json.dump(out,open('/tmp/s8_pts.json','w')); print(json.dumps(out)); print('errors',errs); await b.close()
asyncio.run(main())
