"""Declared assets follow the ordinary native build/install route, from neutral cwd."""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tomllib
from toolchain import ZIRAN_ROOT, pinned, kryon_only

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build/scratch/native-assets-install'
ZIRAN = ZIRAN_ROOT / 'build/bin/ziran'

# The probe's picture is composed in TSX through Kryon's public typed Image
# component (ImageForIcon is the maintained icon API); the offscreen raster,
# asset paths and pixel checks stay native in the .zi host.
APP_TSX = '''import { ImageForIcon } from "kryon/icon";
import { Session } from "kryon/session";
import { Image } from "kryon/tsx/image";

export function ProbeFrame(session: Session): void {
    const home = ImageForIcon(s32(14), {x: 16.0, y: 16.0, width: 64.0, height: 64.0}, "Home");
    <Image session={session} props={home}/>;
}
'''

# The native host owns main, the offscreen raster surface and the colored
# pixel verification; it composes the frame through the TSX app screen.
HOST = '''#import "kryon/Frame"
#import "kryon/session"
#import "kryon/tree"
Raster :: #import "kryon/Cairo";
Probe :: #import "app";

ScanColored :: () -> s32 {
    pixels := Raster.RasterSurfaceData()
    stride := Raster.RasterSurfaceStride()
    changed: s32 = 0
    for y: 0..95 {
        for x: 0..95 {
            at := y * stride + x * 4
            colored := pixels[at] != cast(u8)252 || pixels[at + 1] != cast(u8)250 || pixels[at + 2] != cast(u8)248
            if colored {
                if x < 16 || x >= 80 || y < 16 || y >= 80 { return 6 }
                changed += 1
            }
        }
    }
    if changed < 20 { return 7 }
    return 0
}

#program_export
main :: () -> s32 {
    if Raster.ImageWidth("icons/ui.webp") <= 0 || Raster.ImageHeight("assets/icons/ui.webp") <= 0 { return 1 }
    if !Raster.OpenRaster(96, 96) { return 2 }
    defer { Raster.CloseRaster() }
    session := SessionOpen()
    if !SessionValid(session) { return 3 }
    defer { CloseSession(session) }
    Raster.BeginRasterFrame()
    if BeginFrame(session, cast(u64)1, .{0.0, 0.0, 96.0, 96.0}) != FrameStatus.FrameOk { return 4 }
    Probe.ProbeFrame(session)
    if EndFrame(session) != FrameStatus.FrameOk || !Raster.FinishRasterFrame() { return 5 }
    return ScanColored()
}
'''


def main():
    os.umask(0o077)
    WORK.mkdir(parents=True, exist_ok=True)
    project = WORK / 'project'
    (project / 'src').mkdir(parents=True, exist_ok=True)
    (project / 'assets/icons').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'icons/ui.webp', project / 'assets/icons/ui.webp')
    (project / 'assets/private').mkdir(exist_ok=True)
    (project / 'assets/private/not-public.txt').write_text('Private application data')
    (project / 'assets/readme.txt').write_text('Public asset file')
    (project / 'assets').chmod(0o700)
    (project / 'assets/icons').chmod(0o700)
    (project / 'assets/icons/ui.webp').chmod(0o600)
    (project / 'src/app.tsx').write_text(APP_TSX)
    (project / 'src/host.zi').write_text(HOST)
    manifest = '''[package]
name = "asset_probe"
tool = "kryon"
entry = "src/app.tsx"
module_roots = ["src"]
[install]
bin = "asset_probe"
[toolchain]
git = "https://github.com/ziranlang/ziran.git"
ref = "master"
[dependencies.kryon]
git = "https://github.com/kryonlabs/kryon.git"
ref = "master"
[tool.kryon]
default_profile = "desktop"
[tool.kryon.profiles.desktop]
backend = "desktop"
host = "src/host.zi"
assets = "assets"
assets_include = "icons readme.txt"
[tool.kryon.install]
profile = "desktop"
icon_name = "system-file-manager"
'''
    (project / 'ziran.toml').write_text(pinned(manifest))
    overrides = {'kryon': ROOT, 'ziran': ZIRAN_ROOT}
    local = ROOT / 'ziran.local.toml'
    if local.exists():
        overrides.update({name: (ROOT / path).resolve() for name, path in tomllib.loads(local.read_text()).get('overrides', {}).items()})
    (project / 'ziran.local.toml').write_text(kryon_only('[overrides]\n' + ''.join(f'{name} = "{path}"\n' for name, path in overrides.items())))
    env = os.environ.copy()
    for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'DBUS_SESSION_BUS_ADDRESS', 'SESSION_MANAGER', 'ICEAUTHORITY'):
        env.pop(name, None)
    env['YUE_DESKTOP_RECOVERY'] = '0'
    env['XDG_CONFIG_HOME'] = str(WORK / 'config')
    neutral = WORK / 'neutral'
    neutral.mkdir(exist_ok=True)
    prefix = WORK / 'prefix-private'
    if prefix.exists():
        shutil.rmtree(prefix)
    prefix.mkdir(mode=0o700)

    def run(*args, cwd=project):
        subprocess.run([str(arg) for arg in args], cwd=cwd, env=env, check=True)

    # The project is written fresh each run: a lock left by an earlier
    # toolchain would hold checked packages this toolchain refuses.
    (project / 'ziran.lock').unlink(missing_ok=True)
    run(ZIRAN, 'lock')
    run(ZIRAN, 'tool', 'kryon', 'build', '--profile', 'desktop')
    program = project / 'build/asset_probe-desktop'
    built_assets = Path(str(program) + '.assets')
    assert not (built_assets / 'private').exists(), 'Unlisted data entered the build snapshot'
    assert (built_assets / 'readme.txt').read_text() == 'Public asset file'
    run(program, cwd=neutral)
    stamp=project/'build/generated/desktop/ir/.complete'
    before=stamp.stat().st_mtime_ns
    run(ZIRAN,'tool','kryon','build','--profile','desktop')
    assert stamp.stat().st_mtime_ns==before, 'Unchanged native build regenerated IR'
    make=['make','--no-print-directory','-f',ROOT/'mk/ziran-project.mk',
          'PROJECT_NAME=asset_probe','PROJECT_ENTRY=src/app.tsx','PROJECT_BACKEND=desktop',
          'PROJECT_CODEGEN=c99','PROJECT_PROFILE=desktop','PROJECT_HOST=src/host.zi',
          'ZIRAN_PACKAGE_ID=asset_probe','KRYON_DIR='+str(ROOT),'ZIRAN_DIR='+str(ZIRAN_ROOT)]
    target='build/generated/desktop/ir/.complete'
    def query(*extra):
        return subprocess.run([str(v) for v in [*make,'--question',*extra,target]],
                              cwd=project,env=env,check=False).returncode
    assert query()==0, 'Native IR was already stale before dependency probe'
    upstream=[*sorted((ROOT/'src/backend').glob('gtk_*_linux.zi')),ROOT/'src/backend/file_date_linux.zi']
    for source in upstream:
        # GNU make's what-if models an upstream edit without modifying any
        # canonical source. Dropping host prerequisites is a negative control.
        assert query('--what-if='+str(source))==1, ('Native dependency omitted',source.name)
        assert query('HOST_SOURCES=','--what-if='+str(source))==0, ('Invalid dependency control',source.name)
    binary_before=program.stat().st_mtime_ns
    run(*make,'--what-if='+str(ROOT/'src/backend/gtk_style_linux.zi'),target)
    assert stamp.stat().st_mtime_ns>before, 'Upstream change did not regenerate native IR'
    run(ZIRAN,'tool','kryon','build','--profile','desktop')
    assert program.stat().st_mtime_ns>binary_before, 'Regenerated native IR did not rebuild executable'
    after=stamp.stat().st_mtime_ns
    run(ZIRAN,'tool','kryon','build','--profile','desktop')
    assert stamp.stat().st_mtime_ns==after, 'Native build stopped being incremental'
    print('Native dependency rebuild: GTK/date upstream edits invalidate IR and executable; unchanged builds retain IR',flush=True)
    run(ZIRAN, 'install', '--prefix', prefix)
    installed = prefix / 'bin/asset_probe'
    def check_modes(installation, prefix_mode):
        assets = installation / 'share/kryon/asset_probe/assets'
        assert not (assets / 'private').exists(), 'Unlisted data entered the installation'
        assert (assets / 'readme.txt').read_text() == 'Public asset file'
        entry=(installation / 'share/applications/asset_probe.desktop').read_text()
        assert 'Icon=system-file-manager\n' in entry
        assert not (installation / 'share/pixmaps').exists(), 'Themed icons must remain theme names'
        assert stat.S_IMODE(installation.stat().st_mode) == prefix_mode
        for name in ('bin', 'share', 'share/applications', 'share/kryon',
                     'share/kryon/asset_probe', 'share/kryon/asset_probe/assets',
                     'share/kryon/asset_probe/assets/icons'):
            assert stat.S_IMODE((installation / name).stat().st_mode) == 0o755, name
        for name in ('share/kryon/asset_probe/assets/.kryon-prefix',
                     'share/kryon/asset_probe/assets/icons/ui.webp',
                     'share/kryon/asset_probe/app.title',
                     'share/applications/asset_probe.desktop'):
            assert stat.S_IMODE((installation / name).stat().st_mode) == 0o644, name
        assert stat.S_IMODE((installation / 'bin/asset_probe').stat().st_mode) == 0o755
    check_modes(prefix, 0o700)
    public_prefix = WORK / 'prefix-new'
    if public_prefix.exists():
        shutil.rmtree(public_prefix)
    run(ZIRAN, 'install', '--prefix', public_prefix)
    check_modes(public_prefix, 0o755)
    # Prove independence from the original project and its build snapshot.
    shutil.move(project / 'assets', project / 'assets-hidden')
    shutil.move(Path(str(program) + '.assets'), Path(str(program) + '.assets-hidden'))
    try:
        run(installed, cwd=neutral)
        run(public_prefix / 'bin/asset_probe', cwd=neutral)
        assert (prefix / 'share/kryon/asset_probe/assets/icons/ui.webp').read_bytes() == (ROOT / 'icons/ui.webp').read_bytes()
    finally:
        shutil.move(project / 'assets-hidden', project / 'assets')
        shutil.move(Path(str(program) + '.assets-hidden'), Path(str(program) + '.assets'))
    # Removing the declaration and assets must retain assetsless build/install behavior.
    (project / 'ziran.toml').write_text(pinned(manifest.replace('assets = "assets"\nassets_include = "icons readme.txt"\n', '')))
    (project / 'src/host.zi').write_text('#program_export\nmain :: () -> s32 { return 0 }\n')
    run(ZIRAN, 'install', '--prefix', prefix)
    run(installed, cwd=neutral)
    assert not (prefix / 'share/kryon/asset_probe/assets').exists()
    print('Native declared assets: public file/directory selection, neutral-cwd rendering, private-umask install modes, preserved prefix boundary and assetsless reinstall passed')


if __name__ == '__main__':
    main()
