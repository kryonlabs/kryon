# Working on {{name}} (terminal)

A Kryon application: typed TSX screens over a Ziran model. These are the
project's working agreements, for people and for coding agents.

## Commands

```sh
kryon run            # the desktop window; kryon run tui for the terminal
kryon run --watch    # rebuild and rerun on every save
kryon run tui        # the same interface in a terminal
kryon run --png build/shot.png --width 120 --height 40 # offscreen capture
ziran check          # compile check without opening a window
kryon build portable # one build/{{name}}-portable.zx for every platform
```

## Layout

| File | Contents |
| --- | --- |
| `src/app.tsx` | The frame: the composition root and the app shell |
| `src/<screen>.tsx` | One file per additional screen or component family |
| `src/tasks.zi` | The domain model: records, actions, storage; no Kryon imports |
| `src/look.zi` | The theme preference and preset installation |

## Rules

- Screens compose; the model computes. Persistent state and every action stay
  in the `.zi` model; screens draw state and forward widget results to it.
- Every component takes `session: Session` in its props and forwards it. Build
  the frame's session once with `App.FrameSession(frame)`.
- Widgets report what the user did as typed results (the button's boolean,
  `changed`, `committed`). Handle a widget's result in the frame that drew it.
- Keys stay stable when rows reorder: an explicit `key: u64`, never the loop
  index for reorderable data.
- Sizes come from theme tokens (`kryon/theme`); faces come from the `css`
  package through `class_name` in `ziran.toml`'s pinned dependency.
- Native scalars keep their widths at widget boundaries: `s32(...)`,
  `float32(...)`, `u64(...)`.
- Add dependencies under `[dependencies.*]` in `ziran.toml` and run
  `ziran lock`; never vendor package sources into this repository.

## Where to look

Kryon's docs ship with the package: `ziran pkg path kryon` prints the
checkout. Start with `docs/CHEATSHEET.md`; `docs/RN_TO_KRYON.md` and
`docs/HTML_TO_KRYON.md` map React Native and web habits onto Kryon;
`examples/dashboard` in that checkout is a full application starter.
