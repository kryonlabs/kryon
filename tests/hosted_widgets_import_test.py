"""Exercise hosted widget packages with real provider results, native and portable."""
import os
import re
import subprocess
from toolchain import ROOT, ZIRAN, kryon_test_project

for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'DBUS_SESSION_BUS_ADDRESS', 'SESSION_MANAGER'):
    os.environ.pop(name, None)
os.environ['YUE_DESKTOP_RECOVERY'] = '0'
work = ROOT / 'build/scratch/hosted-widgets'
work.mkdir(parents=True, exist_ok=True)
minimal = work / 'minimal.zx'
subprocess.run([str(ZIRAN), 'bundle', '--project', '--offline', '--root', str(ROOT),
                '--define', 'KRYON_HOSTED_UI', '--entry', 'hosted_widgets_import:Main',
                '-o', str(minimal), str(ROOT / 'tests/hosted_widgets_import.zi')],
               cwd=ROOT, check=True)
assert subprocess.check_output([str(ZIRAN), 'run', str(minimal)], cwd=ROOT, text=True).strip() == '0'
project = work / 'project'
kryon_test_project(project)
def public_imports(source):
    return re.sub(r'#import "(session|tree|geometry|toggle_measure|modal|pointer_input|input_protocol)"',
                  lambda match: '#import "kryon/' + match[1] + '"', source)
fixture = public_imports((ROOT / 'tests/hosted_ui.zi').read_text())
fixture = 'Spinbox :: #import "kryon/spinbox";\nTimePicker :: #import "kryon/time_picker";\n' + fixture
extra = '''    time := TimePicker.Draw(session, TimePicker.Props.{.value = 71})
    if !time.changed || time.value != 72 { return 26 }
    spin := Spinbox.Draw(session, Spinbox.Props.{.value = 13})
    if !spin.changed || spin.value != 14 { return 27 }
'''
fixture = fixture.replace('    return 42', extra + '    return 42')
codec = work / 'codec'
codec.mkdir(exist_ok=True)
codec_source = codec / 'hosted_widgets_contract.zi'
codec_source.write_text(fixture)
# Retain the native codec/state assertions, while every visible widget goes
# through the ordinary typed public TSX component in the consumer module.
widgets = [
    ('Text', 'text', 'Draw', 'Text', 'Props', 'void', ''),
    ('Image', 'image', 'Draw', 'Image', 'Props', 'void', ''),
    ('Button', 'button', 'Draw', 'Button', 'Props', 'bool', ''),
    ('TextArea', 'text_area', 'Draw', 'TextArea', 'Props', 'Result', ''),
    ('Scroll', 'scroll', 'Draw', 'Scroll', 'Props', 'ScrollResult', ''),
    ('Checkbox', 'checkbox', 'Draw', 'Checkbox', 'Props', 'CheckboxValueResult', ''),
    ('Toggle', 'toggle', 'Draw', 'Toggle', 'Props', 'ToggleValueResult', ''),
    ('TextField', 'text_field', 'Draw', 'ControlledTextField', 'Props', 'Result', ''),
    ('TabBar', 'tab_bar', 'Draw', 'TabBar', 'Props', 'Result', 'tabs: Tab[]'),
    ('SegmentedControl', 'segmented_control', 'Draw', 'SegmentedControl', 'Props', 'SegmentedControlResult', 'options: SegmentOption[]'),
    ('Fieldset', 'fieldset', 'Draw', 'Fieldset', 'Props', 'void', ''),
    ('Shape', 'shape', 'Draw', 'Shape', 'Props', 's32', ''),
    ('Shape', 'shape', 'Circle', 'Circle', 'CircleProps', 's32', ''),
    ('Shape', 'shape', 'Ring', 'Ring', 'RingProps', 's32', ''),
    ('Shape', 'shape', 'Triangle', 'Triangle', 'TriangleProps', 's32', ''),
    ('Slider', 'slider', 'Draw', 'Slider', 'Props', 'SliderStep', ''),
    ('Slider', 'slider', 'DiscreteSlider', 'DiscreteSlider', 'DiscreteSliderProps', 'SliderDiscreteStep', ''),
    ('Progress', 'progress', 'Draw', 'Progress', 'Props', 'void', ''),
    ('Overlay', 'overlay', 'Draw', 'DismissibleOverlay', 'Props', 'DismissibleOverlayResult', ''),
    ('Overlay', 'overlay', 'Popup', 'Popup', 'PopupProps', 'PopupResult', ''),
    ('Modal', 'modal', 'ActionModal', 'ActionModal', 'ActionModalProps', 'ActionModalResult', 'actions: ActionModalAction[]'),
    ('Dropdown', 'dropdown', 'Draw', 'Dropdown', 'Props', 'Result', 'options: Option[]'),
    ('TimePicker', 'time_picker', 'Draw', 'TimePicker', 'Props', 'TimePickerResult', ''),
    ('Spinbox', 'spinbox', 'Draw', 'Spinbox', 'Props', 'SpinboxStepResult', ''),
]
imports = ['import { Session } from "kryon/session";']
functions = []
for namespace, module, method, component, props, result, extra in widgets:
    native = 'Native' + namespace
    imports += [f'import * as {native} from "kryon/{module}";',
                f'import {{ {component} }} from "kryon/tsx/{"action_modal" if component == "ActionModal" else module}";']
    name = namespace + method
    fixture = fixture.replace(namespace + '.' + method + '(', 'Screen.' + name + '(')
    if method == 'ActionModal':
        fixture = fixture.replace('decision := ActionModal(', 'decision := Screen.' + name + '(')
    returned = result if result in ('s32', 'bool', 'void') else native + '.' + result
    parameters = ', ' + extra.replace(': ', ': ' + native + '.') if extra else ''
    attributes = ' ' + extra.split(':')[0] + '={' + extra.split(':')[0] + '}' if extra else ''
    if component == 'Scroll':
        attributes += ' children={(view: NativeScroll.ScrollResult): void => {}}'
    expression = f'<{component} session={{session}} props={{props}}{attributes}/>'
    body = expression + ';' if result == 'void' else 'return ' + expression + ';'
    functions.append(f'export function {name}(session: Session, props: {native}.{props}{parameters}): {returned} {{\n    {body}\n}}')
# The public Button reports a click only for native result 1; the unchanged
# codec lane above still requires the exact original host result 47.
fixture = fixture.replace('Screen.ButtonDraw(session, Button.Props.{.id = 47, .label = "Save"}) != 47',
                          'Screen.ButtonDraw(session, Button.Props.{.id = 47, .label = "Save"})')
fixture = 'Screen :: #import "hosted_widget_screen";\n' + fixture
screen = project / 'src/hosted_widget_screen.tsx'
screen.write_text('\n'.join(dict.fromkeys(imports)) + '\n\n' + '\n\n'.join(functions) + '\n')
source = project / 'src/hosted_widgets_contract.zi'
source.write_text(fixture)
for name in ('hosted_ui_provider', 'hosted_widgets_extra'):
    (project / f'src/{name}.zi').write_text(public_imports((ROOT / f'tests/{name}.zi').read_text()))
provider = project / 'src/hosted_widgets_extra.zi'
# Reuse the established host contract bindings, adding the two app-required calls.
script = (ROOT / 'tests/ziran_hosted_ui_test.sh').read_text()
bindings = []
codec_bindings = []
for line in script.splitlines():
    if '--bind ' not in line: continue
    binding = line.split('--bind ', 1)[1].split()[0]
    codec_bindings += ['--bind', binding]
    module, rest = binding.split(':', 1)
    bindings += ['--bind', 'kryon/' + module + ':' + rest]
bindings += ['--bind', 'kryon/timepicker:TimePickerHostedHost=hosted_widgets_extra:TimePickerHostedHost',
             '--bind', 'kryon/spinbox:SpinboxHostedHost=hosted_widgets_extra:SpinboxHostedHost']
codec_bindings += ['--bind', 'timepicker:TimePickerHostedHost=hosted_widgets_extra:TimePickerHostedHost',
                   '--bind', 'spinbox:SpinboxHostedHost=hosted_widgets_extra:SpinboxHostedHost']

def verify(label, cwd, options, bindings, sources, output):
    def run(args):
        return subprocess.run([str(x) for x in args], cwd=cwd, check=True)
    bundle = output / 'contracts.zx'
    run([ZIRAN, 'bundle', *options, *bindings, '-o', bundle, *sources])
    result = subprocess.check_output([str(ZIRAN), 'run', str(bundle)], cwd=cwd, text=True)
    assert result.strip() == '42', result
    native = output / 'c'
    run([ZIRAN, 'build', *options, '--target=c', '--exe', '-o', native, *sources])
    result = subprocess.run([str(native / 'hosted_widgets_contract')], cwd=cwd)
    assert result.returncode == 42, result.returncode
    print(label + ': actual pointer/widgets including TimePicker and Spinbox passed portable and native C', flush=True)

# Internal typed codec coverage retains every original raw provider assertion.
verify('Hosted widget codecs', ROOT,
       ['--project', '--offline', '--root', codec, '--module-path', ROOT / 'tests',
        '--define', 'KRYON_HOSTED_UI', '--entry', 'hosted_widgets_contract:main'],
       codec_bindings, [codec_source, ROOT / 'tests/hosted_ui_provider.zi',
                        ROOT / 'tests/hosted_widgets_extra.zi'], codec)
# The ordinary external package consumer must compose through public TSX.
verify('Hosted public TSX widgets', project,
       ['--project', '--offline', '--define', 'KRYON_HOSTED_UI',
        '--entry', 'hosted_widgets_contract:main'], bindings,
       [source, project / 'src/hosted_ui_provider.zi', provider, screen], work)
