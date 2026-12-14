import json, asyncio
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/neck/'
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE,DATA=__DATA__,P=DATA.parts,MT=DATA.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(620,700);document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x1d1e21);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.55));
const L1=new T.DirectionalLight(0xfff0dd,.6);L1.position.set(-300,500,400);scene.add(L1);
const L2=new T.DirectionalLight(0xffffff,.45);L2.position.set(300,300,-450);scene.add(L2);
const L3=new T.DirectionalLight(0xbfd0ff,.25);L3.position.set(400,100,300);scene.add(L3);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const MAT={lower:mk({color:0x2a2b2f,roughness:.55}),upper:mk({color:0x2a2b2f,roughness:.55}),cap:mk({color:0x2a2b2f,roughness:.55}),ring:mk({color:0x34363b,roughness:.5}),
 wood:mk({color:0xe0c69c,roughness:.75}),motor:mk({color:0x3b5bdb,roughness:.5}),ports:mk({color:0xeeeeee,roughness:.5}),horn:mk({color:0xc9ccd2,metalness:.7,roughness:.3}),
 bracket:mk({color:0x232427,roughness:.6}),magnet:mk({color:0x9aa0a8,metalness:.8,roughness:.3}),m2:mk({color:0xc9ccd2,metalness:.8,roughness:.3}),m3:mk({color:0xc9ccd2,metalness:.8,roughness:.3}),
 head:mk({color:0xdcc196,roughness:.72}),cable:mk({color:0x111111,roughness:.6})};
const W=new T.Group();W.rotation.x=-Math.PI/2;scene.add(W);
const O={};for(const k in P){const m=new T.Mesh(geom(P[k]),MAT[k]);W.add(m);O[k]=m}
const arrows=[];
function arrow(x,y,z0,z1){const dir=new T.Vector3(0,0,Math.sign(z1-z0));const a=new T.ArrowHelper(dir,new T.Vector3(x,y,z0),Math.abs(z1-z0),0xf0c46e,7,5);W.add(a);arrows.push(a)}
function set(vis,off){arrows.forEach(a=>W.remove(a));arrows.length=0;for(const k in O){O[k].visible=vis.includes(k);O[k].position.set(0,0,off[k]||0)}}
const cam=new T.PerspectiveCamera(28,620/700,1,6000);
function view(az,el,dist,tx,ty,tz){const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
window.__set=set;window.__arrow=arrow;window.__view=view;
</script></body></html>'''
open(D + 'neck_r.html', 'w').write(html.replace('__DATA__', open(D + 'neck_r.json').read()))
TY = 'motor ports horn cable'.split()
PANELS = [
  ('p1', ['lower', 'm2'] + TY, dict(m2=-14, motor=46, ports=46, horn=46, cable=46), [(0, 22, 20, 38), (10.25, 18, -30, -16)], (-140, 22, 430, 0, 72, 0)),
  ('p2', ['lower', 'cap', 'wood', 'ring'] + TY, dict(lower=-34, motor=-34, ports=-34, horn=-34, cable=-34, cap=-34, ring=34), [(48, 0, -60, -24), (0, 46, 78, 70)], (-140, 24, 470, 0, 66, 0)),
  ('p3', ['lower', 'cap', 'wood', 'ring', 'upper', 'm3'] + TY, dict(upper=34, m3=58), [(0, 0, 150, 128)], (-150, 26, 470, 0, 92, 0)),
  ('p4', ['lower', 'cap', 'wood', 'ring', 'upper', 'magnet', 'bracket', 'head'] + TY, dict(bracket=48, head=48), [(0, -40, 230, 200)], (32, 18, 720, 0, 150, 40)),
]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=700, height=760)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'neck_r.html'); await pg.wait_for_timeout(4000)
        for name, vis, off, arr, cam in PANELS:
            await pg.evaluate("a=>__set(a[0],a[1])", [vis, off])
            for a in arr: await pg.evaluate("a=>__arrow(a[0],a[1],a[2],a[3])", list(a))
            await pg.evaluate(f"__view({','.join(map(str, cam))})"); await pg.wait_for_timeout(400)
            await pg.locator('canvas').screenshot(path=D + name + '.png')
        print('errors', errs); await b.close()
asyncio.run(main())
