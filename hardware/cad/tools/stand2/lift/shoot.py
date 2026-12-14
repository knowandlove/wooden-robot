import json, asyncio
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/lift/'
P = json.load(open('/home/claude/robot/stand2/whole/parts.json'))
html = r'''<!doctype html><html><body style="margin:0;background:#17181a"><script src="file:///tmp/node_modules/three/build/three.min.js"></script><script>
const T=THREE,P=__DATA__;const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(760,640);R.shadowMap.enabled=true;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x1d1e21);scene.add(new T.HemisphereLight(0xffffff,0x33302b,.5));
const key=new T.DirectionalLight(0xfff0dd,.75);key.position.set(-260,520,420);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-300,right:300,top:340,bottom:-200,far:1600});key.shadow.normalBias=.8;scene.add(key);
[[380,220,-340,.3],[260,90,460,.3],[-200,260,-480,.3]].forEach(a=>{const l=new T.DirectionalLight(0xffffff,a[3]);l.position.set(a[0],a[1],a[2]);scene.add(l)});
const COL={yoga:0xc7cad0,frame:0x2a2b2f,pucks:0x1f2023,slatsA:0xdcc196,slatsB:0xcfb07e,top_lo:0xd2b484,top_hi:0xe2c99f,liner:0x2a2b2f,cart_mag:0x9aa0a8,cartridge:0xc09a62,reader:0x1b7a4b,rholder:0x3a3c41,lower:0x2c2d31,motor:0x3b5bdb,ports:0xeeeeee,horn:0xc9ccd2,cap:0x2c2d31,ring:0x37393e,upper:0x2c2d31,magnet:0x9aa0a8,bracket:0x232427,glass:0x08090c,board:0x1f4fa3};
const up=new T.Group();scene.add(up);const O={};
for(const k in P){const b=atob(P[k]),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);const q=new Int16Array(u.buffer),f=new Float32Array(q.length);for(let i=0;i<q.length;i++)f[i]=q[i]/50;
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(f,3));g.computeVertexNormals();const c=COL[k]??(k[0]=='L'?(+k[1]%2?0xe4cba2:0xd6b98b):0x232427);
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color:c,roughness:.65,transparent:true}));m.castShadow=true;m.receiveShadow=true;O[k]=m;(k==='yoga'?scene:up).add(m)}
const desk=new T.Mesh(new T.CircleGeometry(1500,64),new T.MeshStandardMaterial({color:0x232427,roughness:.95}));desk.rotation.x=-Math.PI/2;desk.receiveShadow=true;scene.add(desk);
const extra=new T.Group();scene.add(extra);
function pill(w,d,r,h,y,col,hole){const s=new T.Shape();const hz=d/2-r;s.absarc(0,hz,r,0,Math.PI,false);s.absarc(0,-hz,r,Math.PI,2*Math.PI,false);if(hole){const p=new T.Path();const r2=r-hole;p.absarc(0,hz,r2,0,Math.PI,false);p.absarc(0,-hz,r2,Math.PI,2*Math.PI,false);s.holes.push(p)}
 const m=new T.Mesh(new T.ExtrudeGeometry(s,{depth:h,bevelEnabled:false,curveSegments:48}),new T.MeshStandardMaterial({color:col,roughness:.7}));m.rotation.x=-Math.PI/2;m.position.y=y;m.castShadow=true;extra.add(m)}
const cam=new T.PerspectiveCamera(28,760/640,1,4000);
window.__shot=(mode,see,az,el,dist,ty)=>{while(extra.children.length)extra.remove(extra.children[0]);const L=mode==='now'?0:12.7;up.position.y=L;
 if(mode==='feet'){[[-34.9,73.8],[34.9,73.8],[-34.9,-73.8],[34.9,-73.8]].forEach(([x,z])=>{const m=new T.Mesh(new T.CylinderGeometry(7,7,12.7,24),new T.MeshStandardMaterial({color:0x232427}));m.position.set(x,6.35+1.5,z);extra.add(m)})}
 if(mode==='plinth'){pill(140,188,70,12.7,2.6,0x232427,7)}
 if(mode!=='now'){const b=new T.Mesh(new T.BoxGeometry(42,11,33),new T.MeshStandardMaterial({color:0xd04a3a}));b.position.set(0,48.6+5.6,-8);extra.add(b)}
 for(const k of ['top_hi','top_lo','slatsA','slatsB','frame','lower','ring'])O[k].material.opacity=see?.18:1,O[k].material.depthWrite=!see,O[k].castShadow=!see;
 const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),-10+dist*Math.cos(a)*Math.cos(e));cam.lookAt(0,ty,-10);R.render(scene,cam)};
</script></body></html>'''
open(D + 'scene.html', 'w').write(html.replace('__DATA__', json.dumps(P)))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=780, height=660)); await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(2500)
        for name, args in (('now', "'now',false,26,9,760,125"), ('feet', "'feet',false,26,9,760,125"), ('plinth', "'plinth',false,26,9,760,125"), ('inside', "'plinth',true,205,32,430,52")):
            await pg.evaluate(f"__shot({args})"); await pg.wait_for_timeout(300); await pg.locator('canvas').screenshot(path=D + name + '.png')
        await b.close()
asyncio.run(main())
