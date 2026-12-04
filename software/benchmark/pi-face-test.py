#!/usr/bin/env python3
"""Visible Chromium/cgroup v2 stress test. Run from a Pi desktop terminal."""
import argparse
import http.server
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def stats(intervals):
    values = sorted(intervals)
    if not values:
        return {"frames": 0}
    return {"frames": len(values), "measured_seconds": round(sum(values)/1000, 3), "fps": round(1000 * len(values) / sum(values), 2),
            "p95_frame_ms": round(values[math.ceil(len(values) * .95) - 1], 2),
            "worst_frame_ms": round(values[-1], 2),
            "over_50ms": sum(v > 50 for v in values)}


def instrumentation(seconds, warmup):
    return '''<script>
const benchStart = performance.now(), benchDuration = SECONDS, benchWarmup = WARMUP;
let benchLast = null, benchBucket = [], benchHidden = false, benchSent = performance.now();
const originalDraw = draw;
function sendBench(done) {
  const payload = {samples:benchBucket, done, hidden:benchHidden,
    viewport:[innerWidth,innerHeight], screen:[screen.width,screen.height], dpr:devicePixelRatio};
  benchBucket=[];
  fetch('/metrics', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
    .catch(()=>{});
}
draw = function(now) {
  const elapsed = (now - benchStart)/1000;
  const phase = Math.floor((elapsed-benchWarmup)/benchDuration);
  mood = Math.max(0,Math.min(3,phase));
  benchHidden ||= document.hidden;
  if (benchLast !== null && elapsed >= benchWarmup && elapsed < benchWarmup+4*benchDuration)
    benchBucket.push([MOODS[mood], now-benchLast]);
  benchLast = now;
  originalDraw(now);
  if (elapsed >= benchWarmup+4*benchDuration && !window.benchFinished) {
    window.benchFinished=true; sendBench(true);
  } else if (!window.benchFinished && now-benchSent >= 1000) {
    benchSent=now; sendBench(false);
  }
};
</script>'''.replace('SECONDS', str(seconds)).replace('WARMUP', str(warmup))


def worker(args):
    # Remain alive after Chromium exits so its cgroup counters can be read.
    browser = subprocess.Popen([args.browser, '--user-data-dir='+args.profile,
        '--no-first-run', '--no-default-browser-check', '--kiosk',
        '--window-size=1024,600', args.url])
    code = browser.wait()
    Path(args.exit_file).write_text(str(code))
    while True:
        time.sleep(1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--memory-mib', type=int, default=512)
    p.add_argument('--cpu-percent', type=int, help='systemd quota: 100 = one full core; default 25%% of online CPUs')
    p.add_argument('--seconds-per-mood', type=int, default=60)
    p.add_argument('--warmup', type=int, default=15)
    p.add_argument('--output', type=Path, default=Path('out/pi-face-test'))
    p.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    for name in ['browser', 'profile', 'url', 'exit-file']:
        p.add_argument('--'+name, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.worker:
        worker(args)
        return 0
    if min(args.memory_mib, args.seconds_per_mood) <= 0 or args.warmup < 0:
        p.error('memory and duration must be positive; warmup cannot be negative')
    quota = args.cpu_percent if args.cpu_percent is not None else 25 * os.cpu_count()
    if quota <= 0:
        p.error('CPU quota must be positive')
    browser = shutil.which('chromium') or shutil.which('chromium-browser')
    if not browser or not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        p.error('Install Chromium and run from a terminal on the Pi graphical desktop (not sudo).')
    if not Path('/sys/fs/cgroup/cgroup.controllers').exists():
        p.error('cgroup v2 required; use current Raspberry Pi OS with systemd.')
    subprocess.run(['systemctl', '--user', 'show-environment'], check=True, stdout=subprocess.DEVNULL)
    display_vars = [v for v in ['DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS'] if v in os.environ]
    subprocess.run(['systemctl', '--user', 'import-environment', *display_vars], check=True)
    output = args.output.resolve() / (time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    output.mkdir(parents=True)
    unit = 'robot-face-bench-'+uuid.uuid4().hex[:10]+'.service'
    face = Path(__file__).resolve().parents[1] / 'face' / 'face.html'
    html = face.read_text().replace('</body>', instrumentation(args.seconds_per_mood, args.warmup)+'</body>').encode()
    batches = []
    done = threading.Event()
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def do_GET(self):
            if self.path != '/face.html':
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html)
        def do_POST(self):
            if self.path != '/metrics':
                self.send_error(404)
                return
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            batches.append(data)
            self.send_response(204)
            self.end_headers()
            if data.get('done'):
                done.set()
    server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = {'status':'incomplete', 'memory_limit_mib':args.memory_mib, 'cpu_quota_percent':quota,
              'online_cpus':os.cpu_count(), 'seconds_per_mood':args.seconds_per_mood,
              'warmup_seconds':args.warmup, 'model':read('/proc/device-tree/model'),
              'kernel':os.uname().release, 'chromium':subprocess.check_output([browser,'--version'],text=True).strip(),
              'metric':'requestAnimationFrame cadence, not physical display presentation',
              'memory_scope':'Chromium process tree plus small supervisor; excludes OS/compositor and some GPU memory'}
    cg = None
    profile = tempfile.mkdtemp(prefix='robot-face-profile-')
    peak = 0
    exit_file = output / 'chromium-exit.txt'
    try:
        if profile:
            command = ['systemd-run','--user','--unit='+unit,
                '--property=MemoryMax='+str(args.memory_mib*1024*1024),
                '--property=MemorySwapMax=0','--property=CPUQuota='+str(quota)+'%',
                '--property=CPUQuotaPeriodSec=10ms','--property=MemoryAccounting=yes',
                '--property=CPUAccounting=yes','--property=OOMPolicy=continue',
                sys.executable,str(Path(__file__).resolve()),'--worker',
                '--browser',browser,'--profile',profile,'--exit-file',str(exit_file),
                '--url',f'http://127.0.0.1:{server.server_port}/face.html']
            subprocess.run(command, check=True)
            cgname = subprocess.check_output(['systemctl','--user','show',unit,'-p','ControlGroup','--value'],text=True).strip()
            if not cgname or cgname == '/':
                raise RuntimeError('No dedicated cgroup was created')
            cg = Path('/sys/fs/cgroup') / cgname.lstrip('/')
            actual = {name:read(cg/name) for name in ['memory.max','memory.swap.max','cpu.max']}
            report['effective_limits'] = actual
            if actual['memory.max'] != str(args.memory_mib*1024*1024) or actual['memory.swap.max'] != '0':
                raise RuntimeError('Memory/swap limits were not applied')
            cpu, period = map(int, actual['cpu.max'].split())
            if abs(cpu/period-quota/100) > .02:
                raise RuntimeError('CPU limit was not applied')
            print('Test running visibly. Keep the face foreground; do not tap or switch windows.', flush=True)
            deadline = time.monotonic()+args.warmup+4*args.seconds_per_mood+60
            while time.monotonic() < deadline:
                for name in ['memory.current','memory.peak']:
                    value=read(cg/name)
                    if value and value.isdigit():
                        peak=max(peak,int(value))
                for name in ['memory.events','cpu.stat']:
                    value=read(cg/name)
                    if value is not None:
                        report[name]=value
                if exit_file.exists():
                    report['chromium_exit_code']=int(exit_file.read_text())
                    report['status']='chromium_exited'
                    break
                active=subprocess.check_output(['systemctl','--user','show',unit,'-p','ActiveState','--value'],text=True).strip()
                if active not in ['active','activating']:
                    report['status']='service_failed'
                    break
                if done.is_set():
                    report['status']='completed'
                    break
                time.sleep(.25)
            else:
                report['status']='timed_out'
            report['chromium_survived']=report['status']=='completed' and not exit_file.exists()
    except (Exception, KeyboardInterrupt) as exc:
        report['error']=str(exc) or 'Interrupted'
    finally:
        # Query systemd before stopping, including when the cgroup has disappeared.
        props=subprocess.run(['systemctl','--user','show',unit,'-p','Result','-p','MemoryPeak','-p','ExecMainStatus'],capture_output=True,text=True)
        report['systemd']=props.stdout.strip()
        for line in props.stdout.splitlines():
            if line.startswith('MemoryPeak=') and line.split('=',1)[1].isdigit():
                value=int(line.split('=',1)[1])
                if value < 2**63:
                    peak=max(peak,value)
        subprocess.run(['journalctl','--user','-u',unit,'--no-pager','-o','short-monotonic'],stdout=(output/'chromium.log').open('w'),stderr=subprocess.STDOUT)
        subprocess.run(['systemctl','--user','stop',unit],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(['systemctl','--user','reset-failed',unit],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        shutil.rmtree(profile, ignore_errors=True)
        server.shutdown()
        report['peak_cgroup_memory_mib']=round(peak/1024/1024,2) if peak else None
        report['peak_source']='kernel memory.peak/systemd when available; otherwise 250ms sampled lower bound'
        report['hidden_during_test']=any(b.get('hidden') for b in batches)
        report['display']= {k:batches[-1].get(k) for k in ['viewport','screen','dpr']} if batches else None
        report['moods']={m:stats([dt for b in batches for name,dt in b['samples'] if name==m]) for m in ['neutral','sun','moon','note']}
        report['valid_duration']=all(v.get('measured_seconds',0)>=args.seconds_per_mood*.9 for v in report['moods'].values()) and done.is_set()
        if report['hidden_during_test']:
            report['status']='invalid_hidden_page'
        (output/'samples.json').write_text(json.dumps(batches))
        (output/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
        print('Report directory:',output)
    return 0 if report['status']=='completed' and report['valid_duration'] else 1


if __name__ == '__main__':
    sys.exit(main())
