// A package consumer checks the public TSX GridMulti composition surface in
// its own project, so the package-private native Draw is out of reach.
import * as NativeGridMulti from "kryon/grid_multi";
import * as Icons from "kryon/icon";
import { GridMulti } from "kryon/tsx/grid_multi";
import { GridMultiProps } from "kryon/tsx/grid_multi";
import { Rectangle } from "kryon/geometry";

// The public composition value a consumer binds, with its checked type.
type Component = (widget: GridMultiProps) => NativeGridMulti.GridMultiResult;

export function main(): s32 {
    const widget: Component = GridMulti;
    const empty_bounds: Rectangle = {x: float32(0), y: float32(0), width: float32(0), height: float32(0)};
    const item: NativeGridMulti.GridMultiItem = {
        key: u64(1),
        label: "Home",
        image: Icons.ImageForIcon(s32(Icons.IconType.IconHome), empty_bounds, "Home")
    };
    const direct = Icons.ImageForIcon(s32(Icons.IconType.IconHome), empty_bounds, "Home");
    if (item.image.asset_path !== "icons/ui.webp" || direct.source.width !== float32(64)) { return s32(1); }
    return s32(0);
}
