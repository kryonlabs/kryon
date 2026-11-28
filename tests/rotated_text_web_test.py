"""Compile the public Text API with both actual browser renderers."""
import os
from pathlib import Path
import subprocess
import sys
from toolchain import ZIRAN, ZIRAN_ROOT, pinned, kryon_only

ROOT=Path(__file__).resolve().parents[1]
env=dict(os.environ)
for key in ('DISPLAY','WAYLAND_DISPLAY','XAUTHORITY','DBUS_SESSION_BUS_ADDRESS','GDK_DISPLAY'):
    env.pop(key,None)
env['YUE_DESKTOP_RECOVERY']='0'
short_temp=ROOT/'build/scratch/t'
short_temp.mkdir(parents=True,exist_ok=True)
env['TMPDIR']=str(short_temp)
env.setdefault('EM_CACHE',str(ROOT/'build/emscripten-cache'))
# Native browser instrumentation stays separate from public screen composition.
PROBE = '''#import "kryon/session"
#import "std/web"
#import "kryon/paint_queue"
frames: s32;
FrameStarted :: () {
    frames += 1
    WebSet(WebGlobal, WebName("__fixtureFrames"), WebNumber(cast(float64)frames))
}
PaintReported :: (session: Session) {
    WebSet(WebGlobal, WebName("__fixturePaint"), WebNumber(cast(float64)PendingPaintCount(session)))
}
'''

APP = '''import * as App from "kryon/app";
import { Session } from "kryon/session";
import { Wrap } from "kryon/text";
import { Text } from "kryon/tsx/text";
import { FrameStarted, PaintReported } from "rotation_probe";

function Frame(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    FrameStarted();
    <Text session={session} props={{key: u64(10n), bounds: {x: 100, y: 100, width: 180, height: 40},
        text: "Rotated", size: s32(32), rotation: 27.5, origin: {x: 90, y: 20}, wrap: Wrap.TextWrapNone}}/>;
    <Text session={session} props={{key: u64(11n), bounds: {x: 100, y: 260, width: 180, height: 40},
        text: "Horizontal", size: s32(32), wrap: Wrap.TextWrapNone}}/>;
    PaintReported(session);
}

export function main(): s32 {
    return App.Run({title: "rotated_text"}, Frame);
}
'''
projects=[]
for backend in ('canvas',):
    project=ROOT/'build/scratch/rotated-text'/backend
    (project/'src').mkdir(parents=True,exist_ok=True)
    (project/'assets').mkdir(exist_ok=True)
    (project/'src/app.zi').unlink(missing_ok=True)
    (project/'src/rotation_probe.zi').write_text(PROBE)
    (project/'src/app.tsx').write_text(APP)
    (project/'ziran.toml').write_text(pinned(
        '[package]\nname="text_rotation"\nentry="src/app.tsx"\nmodule_roots=["src"]\nbridge_modules=["app"]\n'
        '[toolchain]\ngit="https://github.com/ziranlang/ziran.git"\nref="master"\n'
        '[dependencies.kryon]\ngit="https://github.com/kryonlabs/kryon.git"\nref="master"\n'
        '[tool.kryon.profiles.web]\nbackend="'+backend+'"\nassets="assets"\n'))
    (project/'ziran.local.toml').write_text(kryon_only('[overrides]\nkryon="'+str(ROOT)+'"\nziran="'+str(ZIRAN_ROOT)+'"\n'))
    def run(args):
        subprocess.run(list(map(str,args)),cwd=project,env=env,check=True,timeout=600)
    run([ZIRAN,'lock'])
    run([ZIRAN,'tool','kryon','build','--profile','web'])
    projects.append((backend,project))
if '--build-only' not in sys.argv:
    for backend,project in projects:
        run([sys.executable,ROOT/'tests/rotated_text_browser.py',
             (project/'build/text_rotation-web.html').as_uri(),project/'browser-profile',backend])
