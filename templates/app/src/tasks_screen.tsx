// The task-list screen: one card per task, drawn from the model in
// src/tasks.zi. src/app.tsx composes this screen into the frame.
import { CardVariant } from "kryon/card";
import { Session } from "kryon/session";
import { ThemeMetricRole } from "kryon/theme";
import * as Theme from "kryon/theme";
import { Card } from "kryon/tsx/card";
import { Checkbox } from "kryon/tsx/checkbox";
import { Text } from "kryon/tsx/text";
import * as Model from "tasks";

// One line of text in the open column, sized by a type-scale token.
export interface LineProps { session: Session; text: string; role: ThemeMetricRole; }

export function Line(line: LineProps): void {
    <Text session={line.session} props={{bounds: {height: LineHeight(line.role)},
        text: line.text, size: s32(Theme.CurrentThemeMetric(line.role))}}/>;
}

function LineHeight(role: ThemeMetricRole): float32 {
    return float32(Theme.CurrentThemeMetric(role) * 1.4);
}

// One task's checkbox and the model update its change reports.
interface TaskBoxProps { session: Session; index: s32; }

function TaskBox(task: TaskBoxProps): void {
    const box = Checkbox({session: task.session, props: {label: Model.TaskTitle(task.index), checked: Model.TaskDone(task.index),
            bounds: {height: Theme.CurrentThemeMetric(
                ThemeMetricRole.ThemeMetricControlHeightMedium)}}});
    if (box.changed) { Model.SetTaskDone(task.index, box.checked); }
}

// One task as a card: the checkbox row and a detail line. The card grows
// to its content.
interface TaskCardProps { session: Session; index: s32; }

function TaskCard(task: TaskCardProps): void {
    <Card session={task.session} props={{variant: CardVariant.CardOutlined}}>
        <TaskBox session={task.session} index={task.index}/>
        <Line session={task.session} text={Model.TaskDetail(task.index)}
            role={ThemeMetricRole.ThemeMetricTextSM}/>
    </Card>;
}

// Every task, drawn one after another so the cards keep their order.
export interface TaskListProps { session: Session; }

export function TaskList(list: TaskListProps): void {
    for (let index = s32(0); index < Model.TaskCount(); index = index + s32(1)) {
        <TaskCard session={list.session} index={index}/>;
    }
}
