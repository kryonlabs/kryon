// {{name}}: a Kryon application. Frame runs every frame and composes the
// interface from the state in src/tasks.zi; Kryon keeps the widgets between
// frames and reports what the user did. Layout containers place their
// children and theme tokens size them, so no code here computes a position.
//
//   kryon run                     the desktop window (ziran run does the same)
//   kryon run portable            the same interface through the ZX player
//   kryon run web                 a WebGL2 browser page (needs Emscripten)
import * as App from "kryon/app";
import { ButtonEmphasis, ButtonTone, ControlSize } from "kryon/control_props";
import { Props as ButtonProps, ButtonMeasure } from "kryon/button";
import { Gap, ColumnWidth } from "kryon/layout";
import { Session } from "kryon/session";
import * as Theme from "kryon/theme";
import { ThemeMetricRole } from "kryon/theme";
import { Button } from "kryon/tsx/button";
import { Column } from "kryon/tsx/layout";
import { TextField } from "kryon/tsx/text_field";
import { Toggle } from "kryon/tsx/toggle";
import { TitleBar } from "kryon/tsx/title_bar";
import { Line, TaskList } from "tasks_screen";
import * as Look from "look";
import * as Model from "tasks";

// The app bar: the title, and a dark mode switch at its right.
interface AppBarProps { session: Session; }

function AppBar(bar: AppBarProps): void {
    const height = float32(Theme.CurrentThemeMetric(
        ThemeMetricRole.ThemeMetricControlHeightLarge) +
        Theme.CurrentThemeMetric(ThemeMetricRole.ThemeMetricSpace3));
    const title = TitleBar({session: bar.session, options: Model.MenuOptions(), props: {bounds: {height: height}, title: "{{name}}", strong_title: true,
            trailing_width: s32(120)}});
    const toggle = Toggle({session: bar.session, props: {bounds: title.trailing_bounds, label: "Dark", value: Look.Dark()}});
    if (toggle.changed) { Look.SetDark(toggle.value); }
}

// The new-task row: the draft field, and the button that adds it. The
// button or Enter adds the draft. The model copies its text before clearing it.
interface AddTaskProps { session: Session; }

function AddTask(row: AddTaskProps): void {
    const width = ColumnWidth(row.session);
    const field = TextField({session: row.session, state: Model.Draft(), props: {placeholder: "New task", label: "Task"}});
    const add = nativeInit<ButtonProps>({label: "Add task", size: ControlSize.ControlSizeLarge,
        tone: ButtonTone.ButtonToneAccent, emphasis: ButtonEmphasis.ButtonEmphasisFilled});
    add.bounds.width = width;
    add.bounds.height = ButtonMeasure(add).height;
    const pressed = Button({session: row.session, props: add});
    if (pressed || field.committed) {
        if (Model.AddTask(Model.DraftText(), "Rename it in src/tasks.zi")) {
            Model.ClearDraft();
        }
    }
}

export function Frame(frame: App.Frame): void {
    const session: Session = App.FrameSession(frame);
    // First frame: start in the host's theme with the seed tasks.
    if (frame.first) {
        Look.SetDark(Theme.CurrentTheme().dark);
        Model.StartTasks();
    }
    Look.ApplyLook(Look.Dark());
    <Column session={session} props={{bounds: frame.viewport}}>
        <AppBar session={session}/>
        <Column session={session} props={{gap: Gap(ThemeMetricRole.ThemeMetricSpace3),
            gap_override: true, padding: Gap(ThemeMetricRole.ThemeMetricSpace4),
            padding_override: true}}>
            <Line session={session} text={Model.Summary()}
                role={ThemeMetricRole.ThemeMetricHeading3}/>
            <TaskList session={session}/>
            <AddTask session={session}/>
        </Column>
    </Column>;
}

export function main(): s32 {
    return App.Run({title: "{{name}}"}, Frame);
}
