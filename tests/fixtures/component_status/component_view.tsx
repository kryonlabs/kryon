import * as NativeText from "kryon/text";
import { Text } from "kryon/tsx/text";
import { Session } from "kryon/session";

// The status line composition; the native entry keeps schema and count.
export function Screen(session: Session, x: float32, y: float32, label: string): void {
    const props: NativeText.Props = {
        key: u64(102),
        bounds: {x: x + float32(140), y: y + float32(16), width: float32(150), height: float32(28)},
        text: label,
        size: s32(18)
    };
    <Text session={session} props={props}/>;
}
