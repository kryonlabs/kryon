"""Link a C99 profile's verified package artifacts."""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys

from renderer_artifact import renderer_link, renderer_metadata


MARKER = '--kryon-artifact-libraries'


def link_page(command, preloads, shell, modules, assets, *, project, env):
    simd = modules / 'simd128.js'
    baseline = modules / 'baseline.js'
    for output, extra in ((simd, ['-msimd128']), (baseline, [])):
        result = subprocess.run([*command, *extra, '-o', str(output)], cwd=project, env=env)
        if result.returncode:
            return result.returncode
    packer = Path(__file__).resolve().parents[1] / 'mk/web-page.sh'
    with (modules / 'page.html').open('wb') as page:
        return subprocess.run(['sh', packer, shell, simd, baseline, *preloads, *assets],
                              cwd=project, env=env, stdout=page).returncode


def link(args):
    selections = args.artifacts.split(' ')
    if not selections or not all(re.fullmatch(r'[A-Za-z0-9_-]+:[A-Za-z0-9_-]+', value)
                                 for value in selections):
        raise ValueError('invalid native artifact selections')
    command = args.command
    if command[:1] == ['--']:
        command = command[1:]
    if not command or command.count(MARKER) != 1:
        raise ValueError('native artifact link needs a compiler and one library marker')
    helper = args.toolchain / 'scripts/ziran_artifacts.py'
    if not helper.is_file():
        raise ValueError('native artifacts need a newer Ziran toolchain; update ziran')
    spec = importlib.util.spec_from_file_location('ziran_artifacts', helper)
    artifacts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(artifacts)
    env = dict(os.environ, CC=command[0])
    # This variable selects test-only application code at compile time. It
    # must not alter dependency artifact identities or their build outputs,
    # and the generated C already contains the selected code at link time.
    env.pop('KRYON_TEST_DRIVER', None)
    web_page = getattr(args, 'web_page', None)
    flags = []
    preloads = []
    for selection in selections:
        artifact = artifacts.request(selection, args.platform, project=args.project,
                                     ziran=args.toolchain / 'build/bin/ziran', env=env)
        if 'renderer.json' in artifact.rows:
            meta = renderer_metadata(artifact)
            flags.extend(renderer_link(meta, preloads=not web_page))
            if web_page:
                preloads.extend(item['path'] + '@' + item['mount'] for item in meta['preload_files'])
        else:
            artifact_flags = artifact.link_flags(env=env)
            if web_page:
                # The shared consumer resolves embed rows (including dependency
                # rows) to verified files. The HTML carries them once for both
                # WebAssembly variants, with no Emscripten data sidecar.
                tokens = iter(artifact_flags)
                for flag in tokens:
                    if flag == '--embed-file':
                        entry = next(tokens, None)
                        if entry is None:
                            raise ValueError('artifact --embed-file needs SOURCE@MOUNT')
                        preloads.append(entry)
                    elif flag == '--preload-file' or flag.startswith('--preload-file='):
                        raise ValueError('use an artifact embed row to preload a file into a Canvas page')
                    else:
                        flags.append(flag)
            else:
                flags.extend(artifact_flags)
    index = command.index(MARKER)
    command = [*command[:index], *flags, *command[index + 1:]]
    if web_page:
        return link_page(command, preloads, *web_page, args.web_asset, project=args.project, env=env)
    return subprocess.run(command, cwd=args.project, env=env).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--platform', required=True)
    parser.add_argument('--artifacts', required=True)
    parser.add_argument('--web-page', nargs=2, type=Path, metavar=('SHELL', 'MODULE_DIR'))
    parser.add_argument('--web-asset', action='append', default=[])
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        return link(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print('kryon native artifact link: ' + str(error), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
