"""Exercise interactive UTF-8 input through an imported Kryon terminal host."""

import os
from pathlib import Path
import pty
import select
import subprocess
import tempfile
import time


from toolchain import ZIRAN_ROOT, pinned, kryon_only

ROOT = Path(__file__).resolve().parents[1]
ZIRAN = str(ZIRAN_ROOT / "build/bin/ziran")


def run(command, directory):
    environment = os.environ.copy()
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"):
        environment.pop(name, None)
    subprocess.run(command, cwd=directory, env=environment, check=True)


def exercise(binary, directory, keys, expected, marker=None):
    master, slave = pty.openpty()
    transcript = bytearray()
    try:
        process = subprocess.Popen(
            [str(binary)], cwd=directory, stdin=slave, stdout=slave,
            stderr=subprocess.PIPE,
        )
    finally:
        os.close(slave)
    try:
        # The host enters raw mode and paints its first frame before polling.
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            readable, _, _ = select.select([master], [], [], 0.05)
            if readable:
                output = os.read(master, 65536)
                transcript.extend(output)
                if b"\x1b[?1049h" in output:
                    break
            if process.poll() is not None:
                raise AssertionError("terminal host exited before receiving input")
        else:
            raise AssertionError("terminal host did not enter interactive mode")
        if keys is not None:
            os.write(master, keys)
        while process.poll() is None and time.monotonic() < deadline:
            readable, _, _ = select.select([master], [], [], 0.05)
            if readable:
                try:
                    transcript.extend(os.read(master, 65536))
                except OSError:
                    pass
        assert process.poll() is not None, "terminal host did not process input"
        stderr = process.stderr.read().decode(errors="replace")
        assert process.returncode == expected, (keys, process.returncode, stderr)
        if marker is not None:
            while select.select([master], [], [], 0)[0]:
                try:
                    transcript.extend(os.read(master, 65536))
                except OSError:
                    break
            assert marker in transcript, (marker, transcript)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        process.stderr.close()
        os.close(master)


def main():
    with tempfile.TemporaryDirectory(prefix="kryon-terminal-") as directory:
        project = Path(directory)
        (project / "src").mkdir()
        (project / "ziran.toml").write_text(pinned(
            '[package]\nname = "terminal_probe"\nentry = "src/app.tsx"\n'
            'module_roots = ["src"]\nbridge_modules = ["app"]\n\n'
            '[toolchain]\ngit = "https://github.com/ziranlang/ziran.git"\n'
            'ref = "master"\n\n'
            '[dependencies.kryon]\ngit = "https://github.com/kryonlabs/kryon.git"\n'
            'ref = "master"\n\n'
            '[tool.kryon]\ndefault_profile = "tui"\n\n'
            '[tool.kryon.profiles.tui]\nbackend = "terminal"\n'
        ))
        overrides = {
            "kryon": str(ROOT),
            "ziran": str(ZIRAN_ROOT),
        }
        (project / "ziran.local.toml").write_text(kryon_only(
            "[overrides]\n" + "".join(f'{key} = "{value}"\n' for key, value in overrides.items())
        ))
        (project / "src/app.tsx").write_text('''import * as App from "kryon/app";
import { KeyBackspace, KeyDelete, KeyEnter, KeyEscape, KeyLeft } from "kryon/input_protocol";
import { Session } from "kryon/session";
import { KeyboardControlTake, KeyboardTake, TypedCodepointTake } from "kryon/tree_input";
import { Text } from "kryon/tsx/text";
import { WindowQuit } from "kryon/window";

let exitCode: s32 = s32(0);

function Frame(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    <Text session={session} props={{text: "Terminal input probe", bounds: frame.viewport}}/>;
    if (KeyboardControlTake(session, s32(KeyLeft))) { exitCode = s32(51); }
    else if (KeyboardControlTake(session, s32(65))) { exitCode = s32(50); }
    else {
        const key = KeyboardTake(session);
        if (key === s32(KeyLeft)) { exitCode = s32(46); }
        else if (key === s32(KeyBackspace)) { exitCode = s32(47); }
        else if (key === s32(KeyEnter)) { exitCode = s32(48); }
        else if (key === s32(KeyEscape)) { exitCode = s32(49); }
        else if (key === s32(KeyDelete)) { exitCode = s32(52); }
    }
    const typed = TypedCodepointTake(session);
    if (typed === s32(122)) { exitCode = s32(42); }
    else if (typed === s32(233)) { exitCode = s32(43); }
    else if (typed === s32(65)) { exitCode = s32(44); }
    else if (typed === s32(65533)) { exitCode = s32(45); }
    if (exitCode !== s32(0)) { WindowQuit(); }
}

export function main(): s32 {
    App.Run({title: "terminal probe"}, Frame);
    return exitCode;
}
''')
        run([ZIRAN, "lock"], project)
        run([ZIRAN, "tool", "kryon", "build", "--profile", "tui"], project)
        binary = project / "build/terminal_probe-tui"
        exercise(binary, project, b"z", 42)
        exercise(binary, project, "é".encode(), 43)
        exercise(binary, project, b"\x1b[Az", 42)
        exercise(binary, project, b"\xff", 45)
        exercise(binary, project, b"\xc3z", 45)
        # Keys use the codes every Kryon host reports.
        exercise(binary, project, b"\x1b[D", 46)
        exercise(binary, project, b"\x7f", 47)
        exercise(binary, project, b"\r", 48)
        exercise(binary, project, b"\x1b", 49)
        exercise(binary, project, b"\x01", 50)
        exercise(binary, project, b"\x1b[1;5D", 51)
        exercise(binary, project, b"\x1b[3~", 52)
        exercise(binary, project, b"\x1bOD", 46)
        (project / "src/app.tsx").write_text('''import * as App from "kryon/app";
import { Compose, Current } from "kryon/component";
import { Timer } from "kryon/component_lifecycle";
import { Instance } from "kryon/component_types";
import { Milliseconds } from "kryon/ClockLinux";
import { Session } from "kryon/session";
import { Text } from "kryon/tsx/text";
import { WindowQuit } from "kryon/window";

let scheduled: boolean = false;
let fired: boolean = false;
let disposed: boolean = false;

function Wake(instance: Instance): void { fired = true; }
function Cleanup(instance: Instance): void { disposed = true; }

function Frame(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    Compose({session: session, component: "terminal-timer", key: {specified: false, value: u64(0)},
        children: (): void => {
            if (!scheduled) {
                const token = Timer(Current(session), float64(Milliseconds()) / 1000 + 0.15, 0, Wake, Cleanup);
                if (token.serial === u64(0)) { WindowQuit(); }
                scheduled = true;
            }
            <Text session={session} props={{text: fired ? "Timer fired" : "Timer pending", bounds: frame.viewport}}/>;
            if (fired) { WindowQuit(); }
        }});
}

export function main(): s32 {
    const result = App.Run({title: "terminal timer probe"}, Frame);
    return result === s32(0) && fired && disposed ? s32(42) : s32(1);
}
''')
        run([ZIRAN, "tool", "kryon", "build", "--profile", "tui"], project)
        exercise(binary, project, None, 42, b"Timer fired")
    print("Terminal TSX project: input, idle timer delivery, rendered state and cleanup passed")


if __name__ == "__main__":
    main()
