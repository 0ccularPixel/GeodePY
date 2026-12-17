# Geode 6.1.0 SDK coverage audit

This is the first source-level pass over the Geode 6.1.0 public headers. It compares the Geode API surface with GeodePy's actual compiler dispatch, rather than counting DSL declarations as if they were working bindings.

The full local scan is available with:

```powershell
geodepy sdk-coverage C:\GeodeSDK
```

Set `GEODE_SDK` to your SDK checkout if it is stored elsewhere. The command requires Clang and writes `.geodepy/sdk-coverage.md` and `.geodepy/sdk-coverage.json`. Use `--max-headers 0` for all eligible headers (the default), or a smaller number for a quick trial. The report matches method names, so it is a prioritisation aid—not proof of overload, lifetime, or argument compatibility.

## Header-family review

| SDK family | Existing GeodePy coverage | Gaps identified in this pass |
|---|---|---|
| `CCNode` | Position, scale, rotation, skew, anchor, size, z-order, visibility, opacity/colour, hierarchy, lookup, layouts, actions, user flags, keyed user objects, ordering and geometry inspection | More layout-option APIs, grid APIs, full child-array/collection helpers, scheduler and lifecycle methods |
| `CCSprite` | Sprite creation, frame replacement and horizontal/vertical flip control and inspection | Texture access, texture rects, batch-node configuration, animation-frame selection and texture-coordinate operations |
| `CCLabelBMFont` | Text replacement, font scaling, alignment, wrapping width and line-break control | Full font configuration, kerning, rich text and advanced glyph/layout controls |
| `CCMenuItem` / `CCMenu` | Menu button declarations, toggle state, enabled state, selection inspection and callback wiring | Direct menu construction, item activation/selection control, target/selector compatibility and full alignment APIs |
| `CCLayer` | Touch, keyboard, mouse, keypad and accelerometer enablement; touch priority and interval | Typed touch/key event callbacks, touch mode and full dispatcher configuration |
| `geode::TextInput` | Placeholder, label, input modes, filters, text/caret/selection colours, padding, alignment, overflow, scaling, cursor positioning, selection ranges, selected-text retrieval and focus inspection | Cursor/selection range APIs, focus/selection utilities and additional newer convenience methods |
| `geode::ScrollLayer` | Scroll position, touch/content clipping, touch stealing, stencil and scroll-wheel controls | Scrollbar integration, more precise scroll positioning and full touch lifecycle callbacks |
| `geode::NineSlice` | Factory, inset control/inspection, scale multiplier and repeat-centre control | Direct access to individual slices and full inset-struct configuration |
| `geode::SliderNode` | Native factory, drag callback, min/max/value/percent/snap-step, enabled/read-only/bypass, linked TextInput/Label, precision controls and touch priority | Click/release callbacks, linked labels/TextInputs, touch priority, thumb/groove/bar access and custom slider construction |
| `geode::ListView` | A convenience scroll-list factory currently backed by `ScrollLayer` | Actual `geode::ListView` cell model, cell styling, data updates and list events |
| `geode::Button` | Scale multiplier on compatible node handles | A dedicated Geode Button factory, activated/selected/unselected events, display-node/animation/touch controls |
| `Mod` / `Loader` | Basic mod installed/loaded checks, settings and saved values | Metadata/dependency inspection, enable/disable lifecycle, load problems, config/save paths and broader Loader queries |
| `geode::web` | Outbound requests, response callbacks, headers, query parameters, timeouts and generic request interception | Multipart/progress/streaming helpers, more response metadata and complete request mutation coverage |

## Porting order

The next high-value areas are:

1. Complete SliderNode's click/release and linked-label/TextInput API.
2. Port a real Geode ListView rather than treating a ScrollLayer as a list.
3. Add a first-class Geode Button factory and event callbacks.
4. Finish CCNode layout options and CCLayer input events.
5. Expand Mod/Loader inspection and lifecycle controls.
6. Continue through web, filesystem, audio, platform, and remaining Cocos2d headers.

The coverage scanner is intended to be rerun after each batch. New wrappers should add a compiler test, a catalogue entry, and a documentation entry in the same change.
