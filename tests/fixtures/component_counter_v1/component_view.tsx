import * as NativeButton from "kryon/button";
import * as NativeText from "kryon/text";
import { Button } from "kryon/tsx/button";
import { Text } from "kryon/tsx/text";
import { Session } from "kryon/session";

// The counter screen's actual composition. The native component.zi keeps the
// schema, persistent state and owned lifecycle; this TSX module draws.
export function ScreenButton(session: Session, x: float32, y: float32): boolean {
    const props: NativeButton.Props = {
        key: u64(101),
        bounds: {x: x + float32(16), y: y + float32(16), width: float32(96), height: float32(36)},
        label: "Increment"
    };
    return Button({session: session, props: props});
}

export function ScreenLabel(session: Session, x: float32, y: float32, label: string): void {
    const props: NativeText.Props = {
        key: u64(102),
        bounds: {x: x + float32(16), y: y + float32(64), width: float32(180), height: float32(28)},
        text: label,
        size: s32(18)
    };
    <Text session={session} props={props}/>;
}
