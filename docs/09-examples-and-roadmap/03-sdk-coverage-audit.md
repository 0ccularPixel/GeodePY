# Geode 6.1.0 SDK coverage audit

This is the first source-level pass over the Geode 6.1.0 public headers. It compares the Geode API surface with GeodePy's actual compiler dispatch, rather than counting DSL declarations as if they were working bindings.

The full local scan is available with:

```powershell
geodepy sdk-coverage C:\GeodeSDK
```

Set `GEODE_SDK` to your SDK checkout if it is stored elsewhere. The command requires Clang and writes `.geodepy/sdk-coverage.md` and `.geodepy/sdk-coverage.json`. Use `--max-headers 0` for all eligible headers (the default), or a smaller number for a quick trial. The report matches method names, so it is a prioritisation aid—not proof of overload, lifetime, or argument compatibility.

## Header-family review

This table reflects the current Python DSL and compiler, including native factories and callbacks already implemented. It is a prioritisation guide; a wrapper name match is not proof that every overload, lifetime rule, or argument combination is supported.

| SDK family | Current GeodePy coverage | Remaining high-value gaps |
|---|---|---|
| `CCNode` | Transforms, visibility, opacity/colour, hierarchy and lookup, layout, actions, user flags/objects, ordering, geometry inspection and typed node handles | More layout-option APIs, grid helpers, scheduler/lifecycle methods, safer collection iteration and ownership-aware node creation |
| `CCSprite` | Sprite creation, frame replacement, flip control and inspection | Texture access, texture rectangles, batch-node configuration, animation-frame selection and texture-coordinate operations |
| `CCLabelBMFont` | Text replacement, font scaling, alignment, wrapping width and line-break control | Full font configuration, kerning, rich text and advanced glyph/layout controls |
| `CCMenuItem` / `CCMenu` | Declarative menu buttons/toggles, enabled and selected state, callbacks, image buttons and menu construction helpers | More direct menu construction, alignment helpers, activation/selection control and additional item variants |
| `CCLayer` | Menu/page layers, touch/keyboard/mouse/keypad/accelerometer enablement, priority controls and lifecycle/game-event hooks | Typed touch-began/moved/ended callbacks, touch mode and complete dispatcher configuration |
| `geode::TextInput` | Placeholder, labels, input modes/filters, text and caret/selection colours, padding, alignment, overflow, scaling, cursor/selection ranges, focus and text callbacks | More selection/focus convenience methods and richer validation/formatting controls |
| `geode::ScrollLayer` | ScrollLayer factory, child management, clipping, touch behavior, scroll-wheel controls and layout helpers | Scrollbar integration, precise programmatic scrolling and full touch lifecycle callbacks |
| `geode::NineSlice` | Factory, inset control/inspection, scale multiplier and repeat-centre control | Individual slice access and complete inset-struct configuration |
| `geode::SliderNode` | Native factory, drag callback, min/max/value/percent/snap-step, enabled/read-only/bypass, linked text/label controls and precision | Click/release callbacks, richer linked-control configuration and custom thumb/groove/bar access |
| `geode::ListView` | Native `native_list_view` factory backed by Geode's list-cell implementation, plus the simpler ScrollLayer list helper | Runtime data-source updates, richer cell models/styling, selection events and incremental row updates |
| `geode::Button` | `button_node` factory with `@on_button`, animation, touch sizing/priority, drag cancellation, touch swallowing and enabled state | Selected/unselected callbacks, custom display-node/animation configuration and more button state controls |
| `Mod` / `Loader` | Loaded/installed checks, mod metadata, settings and saved values, game/loader version queries | Dependency metadata, enable/disable lifecycle, load problems, config/save paths and broader Loader queries |
| `geode::web` | Outbound requests, response callbacks, headers, query parameters, timeouts, progress callbacks and request interception/cancellation | Multipart uploads, streaming, richer response metadata and complete request mutation coverage |
| Keybind settings | Native setting registration and press/release/both triggers with repeat policy and optional event context | More event context and platform-specific key handling where the SDK exposes it |

## Porting order

1. Finish ownership-aware node and collection APIs, including safe child iteration and scheduler/lifecycle helpers.
2. Complete SliderNode interaction callbacks and visual customization.
3. Expand TextInput and ScrollLayer usability, including scrollbars and focus/selection helpers.
4. Add richer ListView data-source and cell-update APIs.
5. Expand Mod/Loader inspection and lifecycle controls.
6. Continue through audio, filesystem, platform and remaining Cocos2d/Geode headers.
7. Improve SDK scanning so it can report overload/type compatibility rather than only method-name matches.

The coverage scanner is intended to be rerun after each batch. New wrappers should add a compiler test, a catalogue entry, and a documentation entry in the same change.
