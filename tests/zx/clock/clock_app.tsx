import * as App from "kryon/app";
import { Session } from "kryon/session";
import { Text } from "kryon/tsx/text";
import { ProbeClock, ProbePointer } from "clock_state";

function Draw(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    <Text session={session} props={{text: "Clock probe", size: s32(24)}}/>;
}

export function main(): s32 {
    if (!ProbeClock() || !ProbePointer()) { return s32(1); }
    return App.Run({title: "ZX Clock Probe", width: s32(320), height: s32(160)}, Draw);
}
