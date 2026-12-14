import json, asyncio
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/head/'
data = open(D + 'caseb_wood.json').read()
html = r'''<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#17181a}canvas{display:block}</style>
<script src="file:///tmp/node_modules/three/build/three.min.js"></script></head><body><script>
const T=THREE,DATA=__DATA__,P=DATA.parts,MT=DATA.meta;
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(1600,900);R.shadowMap.enabled=true;document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x17181a);
scene.add(new T.HemisphereLight(0xffffff,0x2a2520,.55));
const key=new T.DirectionalLight(0xfff0dd,.62);key.position.set(-300,420,520);scene.add(key);
const rim=new T.DirectionalLight(0xbfd0ff,.30);rim.position.set(420,160,-300);scene.add(rim);
const fill=new T.DirectionalLight(0xffe6c8,.28);fill.position.set(300,60,400);scene.add(fill);const bk2=new T.DirectionalLight(0xfff2e0,.55);bk2.position.set(-420,300,-520);scene.add(bk2);
function geom(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(u.buffer),3));g.computeVertexNormals();return g}
const mk=o=>new T.MeshStandardMaterial(o);
const woodA=mk({color:0xe0c69c,roughness:.75}),woodB=mk({color:0xd2b484,roughness:.75}),black=mk({color:0x232427,roughness:.6}),
 glass=mk({color:0x0a0c12,metalness:.2,roughness:.1}),pcb=mk({color:0x1f4fa3,roughness:.6}),metal=mk({color:0xb9bdc3,metalness:.8,roughness:.3});
const G=new T.Group();scene.add(G);
// explode along w (frame-local z): front block, screen, lid, screws, bracket
const S=24, GAP=54;
const off=[3*S+GAP*2,2*S+GAP*2,1*S+GAP*2,0*S+GAP*2, 0,-S,-2*S,-3*S];
const anchors={};
MT.layers.forEach((L,i)=>{const m=new T.Mesh(geom(P['L'+(i+1)]),i%2?woodB:woodA);m.position.z=off[i];G.add(m);
 anchors['L'+(i+1)]=[i==7?-80:-75,MT.CY+(i==7?72.5:68),L.wf+off[i]-1.3]; anchors['R'+(i+1)]=[89,MT.CY-30,L.wf+off[i]]});
const sc=new T.Group();G.add(sc);sc.position.z=GAP+6;const gl=new T.Mesh(geom(P.glass),glass);const bd=new T.Mesh(geom(P.board),pcb);sc.add(gl);sc.add(bd);
anchors.screen=[-82,MT.CY+30,2.5+GAP+6];
const BR=-3*S-GAP; const br=new T.Mesh(geom(P.bracket),black);br.position.z=BR+12;G.add(br);anchors.bracket=[0,MT.CY-60,-17.9+BR+12];
// screws: behind the lid, pointing at the case, with guide lines through every layer
const SZ=-3*S-24;
function screw(x,y,z){const g=new T.Group();const sh=new T.Mesh(new T.CylinderGeometry(1.5,1.5,10,16),metal);sh.rotation.x=Math.PI/2;sh.position.z=5;g.add(sh);
 const hd=new T.Mesh(new T.CylinderGeometry(2.9,2.9,1.8,20),metal);hd.rotation.x=Math.PI/2;hd.position.z=-0.9;g.add(hd);g.position.set(x,y,z);G.add(g)}
const lm=new T.LineDashedMaterial({color:0xf0c46e,dashSize:3,gapSize:3});
function guide(x,y,z0,z1){const g=new T.BufferGeometry().setFromPoints([new T.Vector3(x,y,z0),new T.Vector3(x,y,z1)]);const l=new T.Line(g,lm);l.computeLineDistances();G.add(l)}
MT.screws.forEach(([x,y])=>{screw(x,y,SZ-10);guide(x,y,SZ+2,2*S+GAP*2-3)});
anchors.screw=[MT.screws[0][0],MT.screws[0][1],SZ-10];
screw(MT.bscrew[0],MT.bscrew[1],BR-14);guide(MT.bscrew[0],MT.bscrew[1],BR-4,-12.7+off[4]-2);anchors.bscrew=[MT.bscrew[0],MT.bscrew[1],BR-14];
const cam=new T.PerspectiveCamera(26,16/9,1,6000);
function view(az,el,dist,tx,ty,tz){const a=az*Math.PI/180,e=el*Math.PI/180;cam.position.set(tx+dist*Math.sin(a)*Math.cos(e),ty+dist*Math.sin(e),tz+dist*Math.cos(a)*Math.cos(e));cam.lookAt(tx,ty,tz);cam.updateMatrixWorld();R.render(scene,cam)}
function proj(p){const v=new T.Vector3(...p);G.localToWorld(v);v.project(cam);return [(v.x+1)/2*1600,(1-v.y)/2*900]}
window.__view=view;window.__anch=()=>Object.fromEntries(Object.entries(anchors).map(([k,p])=>[k,proj(p)]));
</script></body></html>'''
open(D + 'wood_explode.html', 'w').write(html.replace('__DATA__', data))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=1700, height=1000)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + D + 'wood_explode.html'); await pg.wait_for_timeout(2000)
        await pg.evaluate("__view(-128,14,820,0,66,12)"); await pg.wait_for_timeout(300)
        await pg.locator('canvas').screenshot(path=D + 'wood_explode.png')
        a = await pg.evaluate("__anch()"); json.dump(a, open(D + 'wood_explode_pts.json', 'w')); print(errs); await b.close()
asyncio.run(main())
