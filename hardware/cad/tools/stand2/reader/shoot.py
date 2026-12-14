import json, asyncio
from playwright.async_api import async_playwright
D = '/home/claude/robot/stand2/reader/'
P = json.load(open('/home/claude/robot/stand2/whole/parts.json'))
data = {k: P[k] for k in ('liner', 'cartridge', 'reader', 'rholder', 'cart_mag')}
html = r'''<!doctype html><html><body style="margin:0;background:#17181a"><script src="file:///tmp/node_modules/three/build/three.min.js"></script><script>
const T=THREE,P=__DATA__;const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(700,640);document.body.appendChild(R.domElement);
const scene=new T.Scene();scene.background=new T.Color(0x1d1e21);scene.add(new T.HemisphereLight(0xffffff,0x33302b,.7));
[[-300,400,500,.6],[400,200,300,.35],[0,-300,400,.35],[-200,200,-400,.3]].forEach(a=>{const l=new T.DirectionalLight(0xffffff,a[3]);l.position.set(a[0],a[1],a[2]);scene.add(l)});
const col={liner:0x2a2b2f,cartridge:0xc09a62,reader:0x1b7a4b,rholder:0xe0a24a,cart_mag:0x9aa0a8},O={};
for(const k in P){const b=atob(P[k]),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);const q=new Int16Array(u.buffer),f=new Float32Array(q.length);for(let i=0;i<q.length;i++)f[i]=q[i]/50;
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(f,3));g.computeVertexNormals();O[k]=new T.Mesh(g,new T.MeshStandardMaterial({color:col[k],roughness:.6}));scene.add(O[k])}
const cam=new T.PerspectiveCamera(26,700/640,1,3000);
window.__shot=(off,az,el,dist)=>{for(const k in O){const o=off[k]||[0,0,0];O[k].position.set(o[0],o[1],o[2])}const a=az*Math.PI/180,e=el*Math.PI/180,t=[0,26,78];
 cam.position.set(t[0]+dist*Math.sin(a)*Math.cos(e),t[1]+dist*Math.sin(e),t[2]+dist*Math.cos(a)*Math.cos(e));cam.lookAt(...t);R.render(scene,cam)};
</script></body></html>'''
open(D + 'scene.html', 'w').write(html.replace('__DATA__', json.dumps(data)))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport=dict(width=720, height=660)); await pg.goto('file://' + D + 'scene.html'); await pg.wait_for_timeout(1500)
        for name, off, cam in (('a', {'reader': [0, -18, 26], 'rholder': [0, -46, 0], 'cartridge': [0, 30, 0]}, (38, 6, 330)), ('b', {}, (38, 6, 250)), ('c', {}, (150, -18, 250))):
            await pg.evaluate("a=>__shot(a[0],a[1],a[2],a[3])", [off, *cam]); await pg.wait_for_timeout(300); await pg.locator('canvas').screenshot(path=D + name + '.png')
        await b.close()
asyncio.run(main())
