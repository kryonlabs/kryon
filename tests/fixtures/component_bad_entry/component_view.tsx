import * as NativeText from "kryon/text";
import { Text } from "kryon/tsx/text";
import { Session } from "kryon/session";

// The deliberately mismatched entry keeps its text-only composition; its
// nonstandard s32 Frame signature stays in the native entry module.
export function Screen(session: Session, x: float32, y: float32): void {
    const props: NativeText.Props = {
        key: u64(601),
        bounds: {x: x + float32(16), y: y + float32(16), width: float32(180), height: float32(28)},
        text: "bad entry",
        size: s32(18)
    };
    <Text session={session} props={props}/>;
}
