"""Hide, show, close interception, and quit on the Ziran SDL/Cairo host.

Everything runs on a private Xvfb display. The driver only addresses the
window owned by the probe process it started.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from image_test_tools import run


from toolchain import ZIRAN_ROOT, pinned, kryon_only

ROOT = Path(__file__).resolve().parents[1]
ZIRAN = str(ZIRAN_ROOT / "build/bin/ziran")

APP = '''import * as App from "kryon/app";
import { Session } from "kryon/session";
import { Text } from "kryon/tsx/text";
import * as Window from "kryon/window";

let frames: s32 = s32(0);
let hiddenAt: s32 = s32(0);
let intercepting: boolean = false;

function Frame(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    frames = frames + s32(1);
    // Hosts that cannot intercept closing (the terminal) only draw.
    if (frames === s32(1)) { intercepting = Window.WindowInterceptClose(true); }
    if (frames > s32(3000)) { Window.WindowQuit(); return; }
    if (intercepting && hiddenAt === s32(0) && Window.WindowTakeCloseRequest()) {
        Window.WindowHide();
        hiddenAt = frames;
    }
    if (hiddenAt > s32(0) && frames === hiddenAt + s32(1) && Window.WindowVisible()) {
        Window.WindowQuit();
    }
    if (hiddenAt > s32(0) && frames === hiddenAt + s32(20)) { Window.WindowShow(); }
    if (hiddenAt > s32(0) && frames === hiddenAt + s32(22)) {
        if (!Window.WindowVisible()) { Window.WindowQuit(); return; }
        Window.WindowQuit();
    }
    <Text session={session} props={{key: u64(1),
        bounds: {x: 20, y: 20, width: 300, height: 30}, text: "window probe"}}/>;
}

export function main(): s32 {
    return App.Run({title: "window probe"}, Frame);
}
'''

DRIVER = '''import subprocess
import sys
import time
from Xlib import X, display, protocol

app = subprocess.Popen(["./build/window_probe-desktop"])
screen = display.Display()
window_id = None
for _ in range(100):
    found = subprocess.run(["xdotool", "search", "--pid", str(app.pid)],
                           capture_output=True, text=True)
    ids = found.stdout.split()
    if ids:
        window_id = int(ids[0])
        break
    time.sleep(0.1)
if window_id is None:
    app.kill()
    sys.exit("probe window did not appear")
time.sleep(0.5)
window = screen.create_resource_object("window", window_id)
protocols = screen.intern_atom("WM_PROTOCOLS")
delete = screen.intern_atom("WM_DELETE_WINDOW")
event = protocol.event.ClientMessage(window=window, client_type=protocols,
                                     data=(32, [delete, X.CurrentTime, 0, 0, 0]))
window.send_event(event, event_mask=X.NoEventMask)
screen.flush()
time.sleep(0.8)
if app.poll() is not None:
    sys.exit("closing the window quit instead of reporting a request")
if window.get_attributes().map_state == X.IsViewable:
    app.kill()
    sys.exit("window stayed visible after WindowHide")
try:
    code = app.wait(timeout=20)
except subprocess.TimeoutExpired:
    app.kill()
    sys.exit("probe did not quit through WindowQuit")
if code != 0:
    sys.exit(code)

# Interception covers the close button only: the session ending (SIGTERM,
# logout) still quits an app that would otherwise hide to its tray.
app = subprocess.Popen(["./build/window_probe-desktop"])
for _ in range(100):
    if subprocess.run(["xdotool", "search", "--pid", str(app.pid)],
                      capture_output=True).stdout.split():
        break
    time.sleep(0.1)
time.sleep(0.5)
app.terminate()
try:
    code = app.wait(timeout=5)
except subprocess.TimeoutExpired:
    app.kill()
    sys.exit("SIGTERM was treated as a close request")
sys.exit(code)
'''


def private_environment():
    env = os.environ.copy()
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "DBUS_SESSION_BUS_ADDRESS"):
        env.pop(name, None)
    env["HARMONY_DESKTOP_RECOVERY"] = "0"
    return env


def main():
    for tool in ("xvfb-run", "xdotool"):
        assert shutil.which(tool), f"Install {tool} to test the desktop window"
    with tempfile.TemporaryDirectory(prefix="kryon-window-") as directory:
        project = Path(directory)
        (project / "src").mkdir()
        (project / "ziran.toml").write_text(pinned(
            '[package]\nname = "window_probe"\nentry = "src/app.tsx"\n'
            'module_roots = ["src"]\n\n'
            '[toolchain]\ngit = "https://github.com/ziranlang/ziran.git"\n'
            'ref = "master"\n\n'
            '[dependencies.kryon]\ngit = "https://github.com/kryonlabs/kryon.git"\n'
            'ref = "master"\n\n'
            '[tool.kryon]\ndefault_profile = "desktop"\n\n'
            '[tool.kryon.profiles.desktop]\nbackend = "desktop"\n\n'
            '[tool.kryon.profiles.tui]\nbackend = "terminal"\n'
        ))
        (project / "ziran.local.toml").write_text(kryon_only(
            f'[overrides]\nKryon = "{ROOT}"\n'
            f'ziran = "{ZIRAN_ROOT}"\n'
        ))
        (project / "src/app.tsx").write_text(APP)
        (project / "driver.py").write_text(DRIVER)
        env = private_environment()
        run([ZIRAN, "lock"], project, env)
        run([ZIRAN, "tool", "kryon", "build", "--profile", "desktop"],
            project, env)
        run(["xvfb-run", "-a", sys.executable, "driver.py"], project, env)
        # The terminal host links the same window calls and ignores them.
        run([ZIRAN, "tool", "kryon", "build", "--profile", "tui"],
            project, env)
        result = subprocess.run(["./build/window_probe-tui"], cwd=project,
                                env=env, capture_output=True, text=True,
                                timeout=30)
        assert result.returncode == 0, result.stderr
        assert "window probe" in result.stdout, result.stdout
    print("Desktop window hide, show, close interception, and quit: passed")


if __name__ == "__main__":
    main()
