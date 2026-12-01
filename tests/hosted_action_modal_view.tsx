// The package consumer's composed dialog screen: a custom title bar on the
// first frame, an action modal above it and a scoped dismissible modal under
// it. The native guest keeps the host bindings, scope push and assertions.
import * as NativeModal from "kryon/modal";
import * as NativeTitleBar from "kryon/title_bar";
import * as Dropdown from "kryon/dropdown";
import { Session } from "kryon/session";
import { TitleBar } from "kryon/tsx/title_bar";
import { ActionModal } from "kryon/tsx/action_modal";
import { Modal } from "kryon/tsx/modal";

export function ScreenTitleBar(session: Session, props: NativeTitleBar.Props,
    options: NativeSlice<Dropdown.Option>): NativeTitleBar.TitleBarResult {
    return TitleBar({session: session, props: props, options: options});
}

export function ScreenActionModal(session: Session, props: NativeModal.ActionModalProps,
    actions: NativeSlice<NativeModal.ActionModalAction>): NativeModal.ActionModalResult {
    return ActionModal({session: session, props: props, actions: actions});
}

export function ScreenModal(session: Session, props: NativeModal.Props): NativeModal.ModalFrameResult {
    return Modal({session: session, props: props, children: (): void => {}});
}
