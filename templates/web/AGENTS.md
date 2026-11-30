# Working on {{name}}

A Kryon web application: one TSX screen served from a WebGL2 browser page.
These are the project's working agreements, for people and for coding agents.

## Commands

```sh
kryon check      # compile check (no Emscripten needed)
kryon run web    # build and serve the browser page (needs Emscripten)
kryon profiles   # the declared profiles; ziran.toml defines them
```

## Layout

| File | Contents |
| --- | --- |
| `src/app.tsx` | The frame: the whole composition |
| `src/<screen>.tsx` | Split components out here as the page grows |
| `src/state.zi` | The domain model: records, actions, storage; no Kryon imports |

## Rules

- Screens compose; the model computes. Persistent state and every action stay
  in the `.zi` model; screens draw state and forward widget results to it.
- Every component takes `session: Session` in its props and forwards it. Build
  the frame's session once with `App.FrameSession(frame)`.
- Widgets report what the user did as typed results. Handle a widget's result
  in the frame that drew it.
- Native scalars keep their widths at widget boundaries: `s32(...)`,
  `float32(...)`, `u64(...)`. Web requests cannot open local files.
- Add dependencies under `[dependencies.*]` in `ziran.toml` and run
  `ziran lock`; never vendor package sources into this repository.

## Where to look

Kryon's docs ship with the package: `ziran pkg path kryon` prints the
checkout. Start with `docs/CHEATSHEET.md`; `docs/RN_TO_KRYON.md` and
`docs/HTML_TO_KRYON.md` map React Native and web habits onto Kryon;
`docs/canvas.md` covers the browser host.
