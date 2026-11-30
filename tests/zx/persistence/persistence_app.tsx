import * as App from "kryon/app";
import { Session } from "kryon/session";
import { Text } from "kryon/tsx/text";
import { PrepareDocuments } from "persistence_state";

function Draw(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    <Text session={session} props={{text: "Documents ready", size: s32(24)}}/>;
}

export function main(): s32 {
    if (!PrepareDocuments()) { return s32(1); }
    return App.Run({title: "ZX Persistence Probe", width: s32(320), height: s32(160)}, Draw);
}
