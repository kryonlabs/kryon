# React Native to native TSX

Kryon applications compose screens in `.tsx` the way React Native projects
compose them, but the components draw native Ziran widgets through checked
props, and there is no JavaScript runtime, virtual DOM or bridge. A Kryon
`Frame` redeclares the whole interface every frame from the app's state, and
widgets report what the user did as typed results. This page maps React Native
habits onto that model; [the cheat sheet](CHEATSHEET.md) is the full tutorial,
and [HTML and CSS to native TSX](HTML_TO_KRYON.md) maps web habits.

## 1. Concepts

| React Native concept | Native TSX |
| --- | --- |
| `App.tsx` entry and `registerRootComponent` | `src/app.tsx` with `export function main()` calling `App.Run({title, width, height}, Frame)` |
| Component function `(props) => JSX` | An ordinary typed function taking one props interface; JSX statements draw, returned values report events |
| Inline JSX props (`title`, `onPress`) | A nested checked `props={{...}}` record plus the `session`; the press arrives as the call's boolean or record result |
| `useState` | A `let` beside the screen for presentation state; persistent and domain state lives in a Ziran `.zi` model the screen imports |
| Props drilling | Explicit props interfaces; every component receives and forwards the `session` |
| `FlatList` + `key` | A plain `for` loop in the frame; keep `key: u64` stable when rows reorder, never the index |
| `useEffect` / lifecycle | `if (frame.first)` inside `Frame` initializes; results are handled in the same frame that drew the widget |
| `StyleSheet.create` | Native props for structure plus the `css` package for faces: `class_name: CSS.StyleClass("name")` on a parsed sheet |
| Theme context | `kryon/theme` metric tokens and `Theme.SetThemeMode(dark)`; preset packs come from the `css` package |
| `node_modules` package | A `[dependencies.*]` table in `ziran.toml`, resolved by `ziran lock` into `ziran.lock` |
| TypeScript types | The same checked `.tsx` sources compile through Ziran's common IR; there is no second schema to maintain |

Native integers keep their widths: literals at widget boundaries use
`s32(...)`, `float32(...)` and `u64(...)`, and enum members stay
namespace-qualified (`ButtonTone.ButtonToneAccent`). Records cross into native
storage through `nativeRef`, `nativeSlice` and `nativeInit`;
[the TSX contract](CHEATSHEET.md#rules) lists them.

## 2. Widgets

| React Native | Import | Notes |
| --- | --- | --- |
| `View` | `Column`, `Row`, `Stack` from `kryon/tsx/layout` | Children are JSX children or a scoped `children` callback |
| `ScrollView` | `Scroll` from `kryon/tsx/scroll` | The callback receives the scroll view; keep the offset in your state |
| `Text` | `Text` from `kryon/tsx/text` | `props.text`; wrapping and ellipsis are native props |
| headings | `Heading`, `ParagraphText` from `kryon/tsx/page` | Semantic levels instead of font sizes |
| `Pressable`, `Button` | `Button` from `kryon/tsx/button` | Returns `true` on activation; `tone`, `emphasis`, `size` style it |
| `TextInput` | `TextField` from `kryon/tsx/text_field` | Bind `state: nativeRef(draft)`; `committed` reports Enter |
| `Switch` | `Toggle` from `kryon/tsx/toggle` | Result `{changed, value}` |
| checkbox | `Checkbox` from `kryon/tsx/checkbox` | Result `{changed, checked}` |
| `Slider` | `Slider` from `kryon/tsx/slider` | Typed value results; `DiscreteSlider` for steps |
| `Picker` | `Dropdown` from `kryon/tsx/dropdown` | Typed option arrays |
| `ActivityIndicator` | `LoadingIndicator` from `kryon/tsx/loading_indicator` | Native motion |
| `Modal` | `Modal`, `ResolvedModal` from `kryon/tsx/modal` | Scoped children; `ResolvedModal` exposes the content rectangle |
| `Image` | `Image` from `kryon/tsx/image` | Native decode and tint |
| `SafeAreaView` | `Screen` from `kryon/tsx/layout` | The host's content area |
| `FlatList` rows | `ListItem`, `Card` | Compose rows from the same widgets |
| bottom tabs / drawer | `TabBar`, `NavigationBar` | Routing stays in your state; see [navigation](navigation.md) |
| tables | `Grid` from `kryon/tsx/grid` | Shared tracks, resizable columns |

`docs/ui-map.json` is the machine-readable catalogue of every component,
including an `rn` alias per entry where one exists.

## 3. The smallest app

```tsx
// file: src/app.tsx
import * as App from "kryon/app";
import { Session } from "kryon/session";
import { Text } from "kryon/tsx/text";

function Draw(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    <Text session={session} props={{text: "Hello, world!", size: s32(32)}}/>;
}

export function main(): s32 {
    return App.Run({title: "Hello", width: s32(320), height: s32(160)}, Draw);
}
```

## 4. State, events and lists

Keep the domain in `src/model.zi` (plain Ziran: records, actions, storage),
keep presentation state in module `let`s, and compose in `src/app.tsx`. A
counter and a list from the model:

```tsx
// file: src/app.tsx (frame excerpt)
let clicks: s32 = s32(0);

function Frame(frame: App.Frame): void {
    const session: Session = {slot: frame.slot, epoch: frame.epoch};
    if (frame.first) { Model.Open(); }
    if (<Button session={session} props={{label: "Add note",
            tone: ButtonTone.ButtonToneAccent,
            emphasis: ButtonEmphasis.ButtonEmphasisFilled}}/>) {
        clicks += s32(1);
    }
    <Text session={session} props={{text: Model.CountText()}}/>;
    for (let index = s32(0); index < Model.Count(); index += s32(1)) {
        <Card session={session} props={{key: u64(index), variant: CardVariant.CardOutlined}}>
            <Text session={session} props={{text: Model.NoteAt(index)}}/>
        </Card>;
    }
}
```

A JSX element may also be called as a typed function when the frame needs the
result in a value: `const pressed = Button({session, props});`.

## 5. Text input

The field owns its editing storage; your draft is a `TextField.State` and the
model copies bytes out when a note is committed:

```tsx
// file: src/app.tsx - the field and button share one row
let draft: Editing.State = {};

<ResolvedRow session={session} props={{bounds: {height: height}, gap: Gap(Metric.ThemeMetricSpace2),
        gap_override: true}} children={(row: LayoutContainer): void => {
    const add: ButtonProps = {label: "Add", tone: ButtonTone.ButtonToneAccent,
        emphasis: ButtonEmphasis.ButtonEmphasisFilled};
    add.bounds.width = ButtonMeasure(add).width;
    const field = TextField({session: session, state: nativeRef(draft),
        props: {placeholder: "Write a note", label: "Note",
            bounds: {width: row.content.width - add.bounds.width - float32(row.gap)}}});
    if (Button({session: session, props: add}) || field.committed) {
        if (Model.AddNote(Editing.Value(draft))) { Editing.Clear(nativeRef(draft)); }
    }
}}/>;
```

The container's scoped callback receives the resolved row (`LayoutContainer`),
so children declare sizes and the row places them. `ControlledTextField`
instead returns the native editing result each frame for fully controlled
inputs. The cheat sheet's complete screen wires this row end to end.

## 6. A modal sheet

`ResolvedModal` opens a scoped body and reports dismissal and the content
rectangle, the way a RN modal component wraps children:

```tsx
// file: src/app.tsx (frame excerpt)
if (settingsOpen) {
    const modal = ResolvedModal({session: session,
        props: {title: "Settings", width: s32(420), height: s32(300),
            dismiss_on_outside: true}, children: (opened: NativeModal.ModalFrameResult): void => {
            const toggle = Toggle({session: session, props: {label: "Dark", value: dark}});
            if (toggle.changed) { dark = toggle.value; Theme.SetThemeMode(dark); }
        }});
    if (modal.dismissed) { settingsOpen = false; }
}
```

## 7. Styling and theming

Structure lives in props (`bounds`, `gap`, `padding`, theme metric tokens);
faces live in the `css` package, which supports custom properties, media
queries, `:hover`, `:focus` and dark mode. Spacing tokens `Space1`-`Space6`
resolve to 4-24 pixels, and controls have `ControlHeightSmall`-`Large` tokens.

```tsx
// file: src/app.tsx (frame.first excerpt)
if (CSS.CssSheetParse(nativeRef(sheet), "Card.note { border-radius: 14px; gap: 4px; }",
        "app.css", CSS.CssNoImports)) {
    CSS.CssSheetInstall(nativeRef(sheet), CSS.CssDefaultEnvironment(), nativeRef(overrides));
}
// then on widgets: props={{class_name: CSS.StyleClass("note"), ...}}
```

The [dashboard starter](../examples/dashboard/README.md) shows a full
application styled this way: responsive sidebar, search, loading, empty and
error states, and a settings modal, with its sheet in
[`src/styles.zi`](../examples/dashboard/src/styles.zi).

## 8. Navigation

There is no navigation runtime to install; routing is your state, and Kryon
supplies the chrome. The pages starter keeps the selected tab in its Ziran
model and the frame draws that page:

```tsx
// file: src/app.tsx (frame excerpt)
if (<Button session={session} props={{label: "Library", selected: Model.Current() === s32(1)}}/>) {
    Model.Show(s32(1));
}
if (Model.Current() === s32(1)) { Library({session: session}); }
```

For real rails and docks use `NavigationBar` or `TabBar`; the application
applies `result.clicked_route` to its own routing state
([compact navigation](navigation.md)).

## 9. Tooling

| React Native habit | Kryon command |
| --- | --- |
| `npx create-expo-app` | `kryon new hello` (`--template tui\|pages\|web`) |
| `npm start` / Metro | `kryon run`, `kryon run --watch` |
| device / emulator run | `kryon run desktop`, `kryon run web`, portable `.zx` bundles |
| screenshot tests | `kryon run desktop --png build/shot.png --width 390 --height 844 --theme dark` |
| `npm run build` | `kryon build portable` (one `.zx` for every platform) |
| `npm install` | `ziran add <package-url>`, pinned by `ziran lock` |
| type checking | `ziran check` - the same checker compiles `.tsx`, `.ts` and `.zi` together |

## 10. Where to go next

- [The cheat sheet](CHEATSHEET.md) - the project manifest, a complete screen,
  typed results, the layout recipe and a driver test.
- [The dashboard starter](../examples/dashboard/README.md) and the widget
  gallery (`examples/README.md`) for real composition at scale.
- [HTML and CSS to native TSX](HTML_TO_KRYON.md) if you are coming from the
  web instead of React Native.
- [Portable components](COMPONENTS.md) for mounted-instance state, and
  [applications and hosts](APPS.md) for what each platform runs.
