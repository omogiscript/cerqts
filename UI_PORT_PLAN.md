# cerqts: move the UI onto `standard/1/Ui`

Status: **phases 1 and 2 done and running. Phases 3 and 4 written, not compiled.** Next step: build, report errors (phase 3 first, they are independent of phase 4 except in `work.oms`), then walk the "things to check" lists. After that only the canvas prompts and tips are left (see "Still canvas after phase 4").
Repo: https://github.com/omogiscript/cerqts (cloned, last commit seen: `96ecf0e exposed`).
Put this file in the repo root so the next chat can start from it.

## Goal and rule

- Buttons and panels use the Ui library (retained tree, CSS, flex, events).
- Anything that is not user interface stays canvas (Pen2D): grid, parts, wires, buses, scope trace, serial text, SRAM/register data grid, hint lines.
- Where a canvas view sits inside a Ui panel, the Ui body node gives the rectangle (`node.box`) and the canvas draws into it after `ui.frame()`.
- Deliverables are complete rewritten files, not diffs.
- If the Ui library, compiler or stdlib needs a fix, fix it or list it under "Library work". Do not hide it with a workaround in cerqts.
- Compiler quirk: no `return` inside loop bodies.

## What exists today

- Only `src/app/home.oms` uses Ui (`struct Home`: `build`, `sync`, `poll`, `close`; pooled nodes for 64 project rows).
- Everything else is immediate-mode Pen2D:
  - `button`/`buttonC`/`accent` (`app/screens.oms`, `board/widgets.oms`): about 39 call sites.
  - Title bar: `App.chrome` in `app/screens.oms` (window buttons, drag, edge resize, `setDecorated(false)`).
  - `app/leave.oms`: Save / Don't save / Cancel prompt.
  - `app/tabs.oms`: sub-project tab strip (y 72..98, from x 140).
  - `app/code_view.oms`: toolbar, file list, build output panel (editor body is textkit).
  - `board/panels.oms`: palette (4 category tabs, ~45 part buttons, scroll), toolbar (Run, Undo, Redo, Probe, Help, Pause, Step, Clock), help window, make-chip question, value prompt, tooltips, warnings, serial, scope, "?" / Look inside / See through pills.
  - `board/inspector.oms`, `props.oms`: panel with CPU / SRAM / Props tabs, Start / Stack buttons.
  - `board/draw_tools.oms`: draw-mode palette. `board/inside.oms`: inside-view buttons.
- The board decides clicks with hard-coded rectangles: `mx > 130 && my > 48`, `my in [72,98)`, `overInspect`.
- Layout constants everywhere assume: header 48 px, left palette 130 px wide.

## How the Ui library behaves (from the files read)

- `ui.init(win)`, `ui.root()`, `ui.addCss(str)`, `ui.setTheme(fg, bg)`. Colours are `0xRRGGBBAA`.
- `ui.frame()` runs events, cascade, layout, paint, then `gui.run(displayList)`, which **draws immediately** to Pen2D. Call it between `beginFrame` and `endFrame`.
- So: call `ui.frame()` **after** the board canvas to put Ui on top of it. The root must be transparent (`setTheme(fg, 0x00000000)`), or it hides the board.
- **`<button>` is a styled box** drawn by Paint (Open questions, item 1). Inputs, checkboxes, ranges, selects, textareas are **Pen2D widgets** drawn at `endFrame`, on top of everything (canvas included). Cap: 256 widgets. Hidden when `display:none`, in a closed `<details>`, scrolled out, or outside an open modal. No clipping inside scroll areas.
- `ui.wantsMouse()` is valid **after** `frame()`: true when the mouse is over any non-root node, a popup/menu/modal is open, or a drag began on Ui. The board must use last frame's value.
- `ui.wheel(dy)` scrolls the `overflow: auto/scroll` node under the mouse. Returns whether it moved something.
- Keys go to the focused node (or root). Board hotkeys use `win.keyPressed` directly, so they must be suppressed while `ui.ev.textFocused()` is true.
- Controls report through flags valid for one frame: `pressed`, `changed`, `submitted`, `clicked` (bubbles), plus `value`, `checked`, `getValue()`. Per-node handlers exist (`node.onClick` ...), and `ui.poll(&ev)` is a queue.
- `dialog()` must be a direct child of root. `ui.addModal(d)`, `ui.showModal(d)`, `ui.closeModal()`, `ui.modalOpen()`. Esc closes the modal by itself. The modal is centred over a `0x00000099` backdrop; nothing else gets Ui input.
- `UI.TitleBar`: `bar.init(&ui, win, root, "text")` BEFORE other root children (calls `win.setDecorated(false)`); `bar.content` is a flex row between the title and the caption buttons; `bar.update()` each frame AFTER `ui.frame()`. Mark nodes `data-nodrag` if they sit on the bar but are not controls. Bar is 36 px high by default (`.tb`, `.tb-btn` CSS; `bar.height()`); override later with `ui.addCss(".tb{height:48px}.tb-btn{height:48px}")`.
- Positioning (`Layout/Abs.oms`): `position: fixed` places against the viewport and supports `left/right/top/bottom`; both sides set with auto width/height = stretch; `height: N%` works on absolute boxes. A dialog with no offsets is centred.
- CSS (`Types.oms` Style): `minW/maxW/minH/maxH`, `zIndex`, `opacity`, `overflow` (visible/hidden/scroll/auto), `calc()/min()/max()/clamp()`, `var()`, `@media`, flex, grid. Selectors: tag, `.class`, `#id`, `*`, attribute ops, descendant, `>`, `+`, `~`, `:hover :focus :active :checked :disabled :enabled :first-child :last-child :empty`. **No `:not()`, `:nth-child()`, `::before`.**
- Node sugar (`Api.oms`): `row() column() panel() box() spacer(g) label(s) heading(n,s) paragraph(s) button(s) input() checkbox(s) radio(g,s) range(lo,hi) select("a|b") details(s) dialog() separator()`. After creating a node you may set `gap padding grow width height`; call `node.dirty()` if you change them later. `setAttr("class", ...)`, `setStyle("css")`, `setText(s)`, `hide()/show()` (dialog open flag).
- Pattern used by `Home` to hide a node: `setStyle("display: none;")` and restore with `setStyle("")`. Rows made by `row()` have inline `display: flex; flex-direction: row;`, so restore that string instead of `""`.
- The library header says it is **not compiled or run yet**. Expect library bugs.

## Ui API reference (read from the library files, Dec 2026)

Source of truth for the port. Files read: `Root, Tree, Api, Events, Paint (header only), Gui, Control, Popup, TitleBar, Abs, Util, Constants`.
**Also read:** `Ui.oms` (include list only) and `Ui/Types.oms` (Style, Box, TagRow structs). **Also read:** `Ui/Tags.oms`. **Not yet seen:** `Layout/Block.oms`, `Css.oms` / `Css/*`.
`Ui.oms` is just `include`s, so every top-level function (`scrollOffX`, `scrollOffY`, `treeHas`, ...) should be reachable as `UI.<name>` from cerqts (confirm on first build).

### `Ui` (Root.oms)
- `init(win) -> bool`, `initTui(c, r)`, `root() -> Node*`, `destroy()` (frees tree, widgets, sheet, display list). `ready` flag; `frame()` is a no-op before `init`.
- Style: `addCss(str)` (re-parses media queries against the current window size), `clearCss()`, `setTheme(fg, bg)`, `fillWindow` (default true).
- Events: `poll(Event*) -> bool`, `dispatch()`, `wheel(dy) -> bool`, `wheelX(dx)`, `focused()`, `hovered()`, `setContextMenu(bool)`. `ui.ev` is the `Events` struct (`ev.hot`, `ev.focus`, `ev.setFocus(n)`, `ev.textFocused()`, `ev.modal`).
- Popups: `openMenu(x, y, char** items, count)` (max 16 rows, call after `frame()`), `menuPicked() -> int` (-1 none, returned once).
- Modals: `addModal(d)` (max 8), `showModal(d)`, `closeModal()`, `modalOpen()`. Dialog must be a direct child of root. Open dialog becomes `position: fixed`, centred if no offsets, default bg `0x2A2A33FF` if none set; closed dialogs get `display: none`. Esc (key 256) closes it inside `Events.update`. Widgets outside the open modal are hidden (`ctlHideOutside`).
- `wantsMouse()`: true for open modal / popup / context menu / scrollbar drag / drag that began on Ui / `ev.hot` not root. `hot` is set inside `frame()`, so use last frame's value.
- `frame()` order: size check -> `begin` (reset flags) -> `scan` (widgets) -> `update` (mouse, keys) -> `dispatch` -> `win.setCursor(ev.cursor)` -> cascade -> layout -> `ctlGeom` -> paint (only if dirty) -> `gui.run` (every frame).

### `Node` (Tree.oms + Api.oms)
- Creation: `row() column() panel() box() spacer(g) separator() label(s) heading(n,s) paragraph(s) link(s,href) image(id,w,h) button(s) input() password() checkbox(s) radio(g,s) range(lo,hi) progress(v) meter(lo,hi,v) select("A|B") details(s) dialog() tagged(name) newChild(name) addText(s)`. `checkbox`/`radio` return the `<input>` inside a `<label>`.
- Tree: `append insertBefore remove detach destroy firstEl nextEl prevEl contains findId findTag hasClass`.
- Attributes: `setAttr(name, v) getAttr hasAttr removeAttr` (`class`, `id`, `style`, `disabled`, `checked`, `open`, `value`, `min/max/step`, `tabindex`, `placeholder`, `hidden`, `data-nodrag`). `style(css)` **appends** inline CSS, `setStyle(css)` **replaces** it.
- State/values: `setText(s)`, `setValue(s)` / `getValue()`, `setChecked(b)`, `setRange(lo,hi,v)`, `setDisabled(b)`, `setSelected(i)`, `selectedValue()`, `show()/hide()` (dialog `open` flag, only for `<dialog>`/`<details>`).
- Sugar fields (applied after cascade): `gap padding grow width height`; call `dirty()` if changed later.
- Result flags (valid one frame, reset by `begin()` at the start of the next `frame()`): `pressed changed submitted clicked`, plus `value`, `checked`, `text`, `hover`, `focus`, `active`.
- Handlers: `node.on(EV_CLICK|EV_HOVER|EV_KEY|EV_INPUT|EV_CHANGE|EV_FOCUS|EV_BLUR, fn, user)`, with `fn(Node*, Event*, void*) => void`. Click/key/input/change bubble; handlers may set `ev.stop`.
- Scrolling: `scrollTo(x,y) scrollBy(dy) scrollMax() scrollX scrollY`. `box` holds absolute (unscrolled) coordinates. Free functions `scrollOffX(n)` / `scrollOffY(n)` give the offset from scrolling ancestors, so **screen rect = `(box.x + scrollOffX(n), box.y + scrollOffY(n), box.w, box.h)`**.
- `userData` / `destroyFn` hang app data on a node.

### Cost of changes
- `setText`, `setStyle`, `setAttr` always free + dup and mark style/layout. They are **not** no-ops when unchanged: `Work.sync` must cache and skip.
- `setAttr` on `class` etc. calls `markStyle` on the node and every ancestor's `subStyle`, then `markLayout`: a full cascade + layout next frame. Fine on change, bad every frame.

### `UI.TitleBar` (TitleBar.oms)
- `init(&ui, win, root, text)`: calls `win.setDecorated(false)`, adds CSS `.tb .tb-title .tb-btn .tb-mobile .tb-close`, builds `node` (row) = `title` label + `content` row + `minB maxB closeB` buttons. `content` style is `flex-grow:1; min-width:0; overflow:hidden; align-items:center; gap:6px; flex-wrap:wrap;`.
- `update()` after `ui.frame()`: caption buttons, drag, double-click maximise, edge resize (6 px grab zone, min 400x300), resize cursor. `height()` is the real bar height (min 36). `setMobile(true)` hides caption buttons and stops drag/resize.
- Drag area = any non-control, non-`data-nodrag` node under the mouse inside the bar. So labels in `content` drag the window, which is wanted for the title and "unsaved" label.
- **Gotcha:** `content` has `flex-wrap: wrap` plus `overflow: hidden`. With Run/Undo/Redo/Probe/Help/Pause/Step/Clock plus project name, a narrow window wraps the extra buttons onto a second line and clips them. Fix in cerqts with `bar.content.style("flex-wrap: nowrap;")` (later declaration wins) or, if that does not hold, add `flex-wrap` handling to the library.
- **Gotcha:** `.tb` and `.tb-btn` both hard-code `height: 36px`; the 48 px override needs both.

### Positioning (Abs.oms)
- `position: fixed` uses the viewport (`vw`/`vh`), never the parent. `left+right` (or `top+bottom`) with auto size = stretch. `height: N%` is of the containing block. `<dialog>` with no offsets is centred.
- Only a fixed/absolute node's own offsets are used; there is no static-position fallback (no offsets = top-left of the containing block). Give every fixed node explicit offsets.

### Display list backend (Gui.oms)
- Draws fill / rounded fill / per-corner radii / gradient / border / text / clip / image through Pen2D every frame. Text is the 8x16 bitmap font scaled by `fontPx / 16`; bold = drawn twice; italic ignored. So **font sizes are scaled bitmap sizes, not a real font**: pick sizes that keep the existing look (e.g. 13/14/16/32).

### Style notes (Types.oms)
- `Style` has `display position color bg fontPx bold/italic/underline/strike textAlign whiteSpace hidden(visibility) width/height/min/max margin padding border radius overflow opacity zIndex top/right/bottom/left flex(dir wrap grow shrink basis gap alignItems alignSelf justify) grid cursor listStyle` plus gradients, one box-shadow, one text-shadow. `radius` per-corner is supported. `Box` is absolute coordinates in layout units (GUI: 1 unit = 1 px).

### Constants worth knowing
- Colours `0xRRGGBBAA`. `UNSET = -1.0`. No negative literals in the language: write `0 - 1`. `EV_*` ids, `CK_*` control kinds, `DP_*`, `PS_*`, `OV_*`.

## Open questions about the library

1. **RESOLVED (Tags.oms): `<button>` is a styled box** (`NK_BOX`, `CK_BUTTON`, default bg `0x3A3A46FF`, padding 8, centred text). Paint draws it, so every CSS property applies, it is clipped by scroll areas, z-ordered and hit-tested like any node, and it uses no Pen2D widget. `Control.oms`'s header and the older plan text were out of date. Consequences:
   - Palette, toolbars, tabs, caption buttons, dialog buttons: **no 256-widget cap, no draw-on-top problem, no scroll-clipping problem.**
   - Only `input` (text/checkbox/radio/range), `textarea`, `select` and `<input type=button|submit>` are Pen2D widgets (drawn at `endFrame` above everything, unclipped, 256 cap). cerqts uses none of them in phases 1-3 unless the value/name prompts move to Ui.
   - `pressed` on a box button is set when the mouse is released on the node that got the press (`Events.clickElement`), so it is valid for the rest of that `frame()` and cleared by `begin()` next frame.
2. **Focus after click.** A clicked box button takes focus, and `Events.update` then treats Enter and Space as a click on the focused element. Board hotkeys on Space / Enter would also fire the last-clicked button. Plan: after handling a press, call `ui.ev.setFocus(nullptr)` (or the library should skip focus-on-click for buttons).
3. **Cursor.** `ui.frame()` calls `win.setCursor(ev.cursor)` every frame. If the board sets its own cursor, set it **after** `ui.frame()` and before `bar.update()` (the bar may override for resize edges).
4. **`fixed` + scroll.** Paint notes "NEXT: fixed elements ignoring ancestor scroll". Keep every fixed node a direct child of root, and root non-scrolling.

## Phase 1 as written (not compiled)

Scope grew by two items: the Ui title bar is opaque and 48 px, so it would have hidden the canvas toolbars of the **inside view** (Back/Run/Pause/Step/Clock) and the **Code view** (Reload / Open in editor / Build, sketch note). Both moved into `bar.content` in phase 1.

New: `app/theme.oms` (shared CSS, `Th.apply(&ui)` after `TitleBar.init`), `app/work.oms` (`Work`, `View`, `W_*`, `MODE_*`), `app/actions.oms` (App fragment: `fillView`, `doAct`, `tabAct`, `buildNow`).
Changed: `app/app.oms` (frame order, `workspace()`, `run()`), `screens.oms` (`chrome` deleted; `button/accent/buttonC/fitW` stay for the Code view's file list until phase 3), `leave.oms` (`leavePrompt` -> `finishLeave`), `tabs.oms` (strip drawing deleted), `code_view.oms` (toolbar deleted, Ctrl+B kept), `home.oms` (title bar + theme), `board/board.oms` (`uiMouse`), `controls.oms`, `panels.oms` (Run..Clock buttons and header fill deleted), `inside.oms` (toolbar deleted).
Library patch (to copy over `standard/1/Ui/Controls/TitleBar.oms`): `guardClose` / `closeAsked` (app intercepts the close button) and `minW` / `minH`.

Frame order now: clear, canvas (board or code view), `work.run()` (sync, `ui.frame()`, `bar.update()`, clear focus, collect presses), `board.uiMouse = ui.wantsMouse()` for the next frame.

Behaviour changes: the window border outline is gone; the leave question is a modal over a blank window (as before nothing under it reacts); the close button cannot cancel the question (the modal blocks it: use Cancel or Esc); "unsaved" has no dot.

Things to check on first run (unverified):
1. `line-height` centring of text in 32/48 px buttons (if text sits at the top, add padding instead).
2. `.on` / `.tab` class order and `flex-wrap: nowrap` on `bar.content` overriding the library's inline style.
3. Fixed rows shrink-wrap (`row2`, `tabRow`): if they stretch, give them a width.
4. `UI.TitleBar` guard fields need the patched TitleBar.
5. Title bar width at 720 px with all tools shown: the right-hand tools clip.
6. `char*[16]`, `int[16]` fields in `View` and `Work` compile.

## Phase 2 as written (not compiled)

New: `board/palette.oms` (table: `count(tab)`, `label(tab,i)`, `kind(tab,i)`; the Chips tab reads `board.lib`).
Changed: `app/work.oms` (palette, make-chip dialog, help dialog, one modal at a time), `app/theme.oms` (`.palette .cat .pal .gold .txt .hl .help`), `app/app.oms` (palette tip drawn after the Ui), `board/panels.oms` (`tool()`, palette drawing, `helpWindow`, make-chip question deleted; `paletteTip` added), `board/controls.oms` (palette wheel branch deleted), `board/board.oms` (`palScroll`, `palBottom`, `hoverKind`, `helpNew` removed).

- Palette: fixed left panel, 2x2 category buttons, then a scrolling list of 96 pooled buttons. The list scrolls with `ui.wheel`, called by `Work.run` before `ui.frame()`; the board skips zoom while `uiMouse`. Hidden in draw mode (its canvas palette stays until phase 4).
- Dialogs: leave > make chip > help, one `ui.modal`. `Work` opens the one wanted (`want` vs `cur`); Esc closes the modal and `Work` clears `askMake` / `helpOpen` / `leaving`. The board's own Esc / H handling still works.
- Palette tip: `Work.hoverKind` / `hoverChip` (from `node.hover` after `frame()`), drawn by `board.paletteTip` after the Ui frame, so it lies over the palette. Chip buttons now have a tip with the full name.
- Behaviour changes: long chip names are clipped to the 110 px button (the old canvas button grew past the panel). While a dialog is open the window buttons and title-bar drag are blocked by the modal (library item below).

Things to check on the first run (unverified):
1. The palette list scrolls with the wheel and does not zoom the board; the list ends at the window bottom (flex column with `flex-grow` and `min-height: 0`).
2. 2x2 category buttons wrap inside 118 px.
3. Clicking a palette button adds the part at the screen centre, as before; chips tab adds a chip.
4. Help (button and H key) and Make chip dialogs open, switch topics, close with Esc; H still closes help.
5. `scrollTo(0.0, 0.0)` signature, `hover` flag on a node after `frame()`.

## Phase 3 as written (not compiled)

Changed: `app/work.oms` (file list and build output nodes, `W_FILE`), `app/actions.oms` (`fillView` builds the file labels and the eight output rows, `fileAct`), `app/theme.oms` (`.files .file .out .ol`), `app/app.oms` (label buffers; `fitW` deleted), `app/screens.oms` (`button` / `accent` / `buttonC` deleted: nothing in `app/` draws canvas buttons now), `app/code_view.oms` (`fileList` and the output drawing deleted). `code()` is now only the editor (textkit) and Ctrl+B.

- File list: fixed column at left 8 / top 56, up to 24 pooled buttons (16 chips + 8 programs, as `prog0` allows). The open file is the blue one; clicking it does nothing, as before. Switching is refused while a build runs.
- Output: fixed panel along the bottom, 146 px, eight line rows (160 characters each, cut like before), red when the output is an error. It covers the bottom of the window, so the editor ends 150 px above it as before.
- The Code view toolbar and notes were already in the title bar (phase 1), so nothing more moved there.

Things to check on the first run (unverified):
1. File buttons: switching chips / memory programs, the blue highlight, the 8 px gap.
2. Output rows start 4 px from the panel top and each row is 16 px (the old canvas text pitch). If rows are taller, tune `.ol`.
3. Empty paragraphs (`paragraph("")`) accept `setText` later (also used by the help dialog from phase 2).
4. Ctrl+B and clicks on the editor still work with the Ui panels over the window edges.

## Phase 4 as written (not compiled)

New: `app/work_panels.oms` (a fragment of `struct Work`, pulled in with `include "work_panels.oms"` like the App and Board fragments: `buildPanels`, `resetPanels`, `syncPanels` / `syncInspector` / `syncProps` / `syncDraw` / `syncPills`, `runPanels`, `wheelInspector`, `overlay`).
Changed: `app/work.oms` (constants `V_INS..V_LAST`, `PROWS`, fields, the includes, imports `Io M F Ch`), `app/theme.oms` (`.sbtn .pval .pex .pdef .insp .ihead .ibar .ibody .iprops .prow .plab .pwide .punit .ph .faint .dpal .dw .dh .sw .pill .pillq`), `app/app.oms` (`work.overlay` after `work.run`), `board/inspector.oms` (panel, tabs, `smallButton` deleted; `inspCpu`, `inspSram`, `inspSp`, `sramToStack`, `sramRows()` from `sramVis`), `board/props.oms` (`propsView` / `propsChip` replaced by data methods `propsMode`, `propsNameText`, `propsValueText`, `propsRowExposed`, `propsRowSet`, `propsRowPress`, `propsRowDef`, `propsNamePress`), `board/draw_tools.oms` (`artPalette` replaced by `artToolSet`, `artFillFlip`, `artColorSet`, `artRadNext`, `artLwNext`, `artDelete`, `artCopy`, `artShownRad/Lw`, `artHints`), `board/controls.oms`, `board/panels.oms`, `board/frame.oms`, `board/widgets.oms` (`button` / `buttonC` deleted), `board/board.oms` (`sramVis`).

- **Inspector**: fixed Ui panel on the right (`.insp`: top 96, right 8, bottom 120, width 320). Header row: title and the CPU / SRAM / Props buttons. SRAM tab, with a chip running: a row with Start / Stack. `iBody` is an empty column that takes the rest: after `ui.frame()` `Work.overlay` reads `iBody.box` and calls `Board.inspCpu` / `inspSram` (and `inspSp` into the Start / Stack row), so the register, SRAM and pin text stay canvas but sit inside the panel. Text that would run past the bottom edge is left out (`itext`).
- **Props tab**: all Ui. Title and up to three hint lines (set when the mode changes), a name button (a wheel only), 16 pooled rows (label, value button, unit, `ex`, `def`), and the board's note. A value button shows the typed text with a trailing `_` while it is being typed (typing itself is still `TYPE_PHYS` / `TYPE_LABEL` in the board). Row texts are cached, so only a change restyles.
- **Mouse and wheel**: the board's `mx > 130 && my > 48` and `overInspect` are gone; `uiMouse` does it all (the inspector, both palettes and the pills are Ui nodes). The wheel over the SRAM view scrolls its rows (`Work.wheelInspector`, before `ui.frame()`); the rows that fit come from the body height (`Board.sramVis`, set each frame by `overlay`).
- **Draw mode palette**: a second left panel (`.palette .dpal`, scrolls when the window is short, which the canvas one could not). Move / Rectangle / Line / Circle / Text (the chosen one blue), Outline / Solid, a swatch row of 16 plain Ui buttons (`.sw`, 24x22, the fill colour set inline from `F.shapeColor`, white edge on the chosen one), Corner, Line, Delete / Copy, Show / Hide on face (only when a showable part is selected), Snap, Done. What each button does is in `draw_tools.oms`, unchanged in effect. The two help lines stay canvas, now at y 104 / 120 (the tab strip covers 72..98).
- **Pills**: one fixed row (`?`, Look inside, See through / Make solid) that follows the selected part; `Work.syncPills` rewrites its `left` / `top` only when the spot changed (never above y 50, under the title bar). Their mouse code in `Board.input` is gone; the keys H, Enter and V stay. Hidden while a dialog is open.
- **Inside view**: nothing left to move (its toolbar went into the title bar in phase 1); `inside.oms` is untouched.

Behaviour changes: the inspector's bottom edge follows the window (120 px up) instead of a fixed 524 px, and the panel is opaque; it is hidden while a dialog is open; the pills never go under the title bar; every button now acts on release, not on press; draw-mode help lines moved down 12 px.

Things to check on the first run (unverified):
1. `include "work_panels.oms"` inside `struct Work` resolves (same directory as `work.oms`); `Node.box` has float `x y w h`.
2. Inspector: panel size, the three tab buttons on one line, CPU text starts just under the header and stays inside the panel; the SRAM tab shows rows to the bottom edge; the wheel scrolls them and does not zoom; Start / Stack work; "SP 0x..." sits at the left of the Start / Stack row.
3. Props: row widths fit in 300 px (a chip's rows use the wide label and no unit label); typing in a value works (click, type, Enter; Esc or a click elsewhere cancels); `ex` turns blue, `def` appears only on a changed field.
4. Draw palette: tool and swatch highlight follow the clicks and the selected shape; Corner / Line labels show the selected shape's value; the palette scrolls with the wheel in a short window; a click on it does not draw.
5. Pills: appear beside the selected part, follow it while dragging and panning without flicker, `?` opens help, Look inside / See through work, a click on a pill does not select or drag the part under it.
6. Swatch style strings (`background-color: #RRGGBB; border: 2px solid #FFFFFF;`) override the button defaults; `snprintf` with `%06X` and `(u32 >> 8) as int` compiles.
7. `let ex: Ch.Exposed;` (about 800 bytes) as a local in `syncProps` / `propsMode`, read only in mode 2.

## Still canvas after phase 4

Grid, parts, wires, buses, scope, serial text, hint lines, warnings, the register / SRAM / pin text in the inspector, tooltips (part, pin, palette), and the typing prompt (`TYPE_VALUE`, `TYPE_LABEL`, `TYPE_SHAPE`, `TYPE_TAB`, `TYPE_SERIAL`; see "Open decision"). `near()` is the only function left in `board/widgets.oms`.

## Design

### One Ui per screen, destroyed on leaving

Like `Home` today. Keeps within the 256-widget cap and clears leftover widgets.

| Screen | Struct | Contents |
| --- | --- | --- |
| Home | `Home` (exists) | title bar + project page |
| Workspace + Code view | `Work` (new, `app/work.oms`) | title bar, toolbar rows, palette, tabs, dialogs; code view as a subtree shown with `display:none` toggling |

- A shared CSS string lives in `app/theme.oms` and is added by every screen (colours already used: bg `0x0E1016`, panel `0x161923`, button `0x1E2230`, hover `0x2B3148`, accent `0x3563D9`/`0x4B7BF2`, text `0xE8ECF8`, dim `0x9A9AB0`, warn `0xFFB74D`, error `0xFF8A80`, border `0x343A52`, run green `0x2E7D4F`, stop red `0xB23B3B`).
- `Work` follows the `Home` pattern: `build(win)`, `sync(...)` pushes state into nodes **only when it changed** (cache the last value; avoid per-frame restyle), `poll()` returns what was pressed. Board-level actions call the board directly; app-level actions return codes.
- Node pools for dynamic lists (palette buttons, sub-tabs, file list), relabelled and rebound on change.
- Palette entries move from ~45 hand-placed `tool()` calls into a table: `board/palette.oms` with `count(tab)`, `label(tab,i)`, `kind(tab,i)`. Chips tab reads `lib.chips`.

### Layout

- Title bar 48 px (override). `bar.content` holds: Home button, project name, "unsaved" label, Run, Undo, Redo, Probe, Help, Pause, Step, Clock (the last three only while running).
- Second row at y 56, right-aligned: Code, Make chip, Draw, Inspect. Use `position: fixed; top: 56px; right: 8px` (right-aligned fixed is supported). Do not make it a full-width strip: the empty part would eat board clicks.
- Tabs row: fixed, `top: 72px; left: 140px`. Pool of ~16 tab buttons plus `+`.
- Palette: fixed `left: 0; top: 48px; bottom: 0; width: 130px`, flex column: 2x2 category buttons, then a `flex-grow: 1; min-height: 0; overflow-y: auto` list. Reset `scrollY` on category change. Hidden in draw mode (draw palette stays canvas until phase 4).
- Dialogs (direct children of root, `addModal`): leave prompt, make-chip question, help window.
- Tooltips: palette tip drawn on canvas **after** `ui.frame()`, anchored at x 140 (so widgets do not cover it); part-hover tip stays canvas.

### Frame order in `run()`

1. clear background
2. board world draw (grid, parts, wires)
3. board canvas HUD (hint lines, warnings, serial, scope)
4. `work.sync(...)`, `ui.frame()`, then `bar.update()`
5. canvas overlays that must be above Ui (tooltips, inspector data until phase 4)
6. `Board.uiMouse = ui.wantsMouse()` (used next frame)

### Input rules

- `Board.uiMouse` replaces the hard-coded `130/48/72..98` checks in `input()`, plus the palette-wheel branch. In `input()`: if `uiMouse` and the wheel moved, call `ui.wheel(-wheelY * 60)` and skip zoom.
- Board hotkeys do nothing while `ui.ev.textFocused()`.
- Dialog flags (`helpOpen`, `askMake`, `leaving`) stay the source of truth. `sync` opens or closes the modal to match, and a modal closed by Esc clears the flag. `board.input()` already early-returns while `askMake`/`helpOpen`.
- Value / pin-name / serial / tab-name prompts (`TYPE_*`) stay canvas in phases 1-3. Open decision below.

## Phases

1. **Shell.** `app/theme.oms`, `app/work.oms`, title bar via `UI.TitleBar` (delete `App.chrome`), toolbar rows, tabs, leave dialog. `Home` gets the shared theme and title bar. Delete `App.button/accent/buttonC/fitW` once unused in `app/`.
2. **Workspace panels.** `board/palette.oms` table, palette panel, make-chip dialog, help dialog, palette tooltip, `uiMouse` and key gating in `controls.oms`/`mouse.oms`/`keys.oms`. Slim `panels.oms` down to canvas HUD only.
3. **Code view.** Toolbar (Reload, Open in editor, Build/Install), file list, build output panel as Ui. Editor body stays textkit. Replace `dragL/dragR` bookkeeping with the title bar content row.
4. **Inspector and draw mode.** Inspector panel chrome and tabs (CPU / SRAM / Props, Start / Stack) as Ui; register/SRAM/pin text stays canvas drawn into the body node's rectangle. Draw-mode palette. Inside-view toolbar. "?" / Look inside / See through pills. Then delete `button`/`buttonC` from `board/widgets.oms`.

Phases 1-4 are all written. Each phase should leave the app buildable. Files I have not read yet and will need for phases 2-4: `board/keys.oms`, `mouse.oms`, `props.oms`, `inside.oms`, `draw_tools.oms`, `make_chip.oms`, `see_through.oms`, `app/projects.oms`.

## Library work (fix in `standard/1/Ui`, do not work around)

Confirmed fine, no change needed: fixed positioning with right/bottom, min/max sizes, z-index, `overflow: auto`, `calc()`, `:hover`/`:active`, modal dialogs, title bar.

Expected to need changes (confirm by running):
- `wantsMouse()` only valid after `frame()`. Add `ui.hit(x, y)` (or similar) usable before drawing.
- ~~Widgets not clipped in scroll areas / 256 widget cap~~: no longer a blocker, since buttons are boxes. Revisit only if value/name prompts move to a Ui `input`.
- `setText` / `setStyle` / `setAttr` should be no-ops when the value is unchanged (avoids per-frame restyle).
- No `:not()` / `:nth-child()` (use classes for now; list for later).
- Screen rectangle helper for canvas-in-panel drawing: `scrollOffX/Y(n)` already exist in `Events.oms`; add `Node.screenRect()` (or export them) so cerqts need not repeat the maths. Phase 4 reads `node.box` directly, which is right only because the panels are fixed children of the non-scrolling root; use the helper as soon as a canvas view sits in a scrolling node.
- `TitleBar.content` forces `flex-wrap: wrap` + `overflow: hidden`: add a `bar.setWrap(false)` or similar.
- Moving a fixed node (the pills follow a part) rewrites its style and so restyles the whole tree each frame while the part moves: add a layout-only `node.setPos(left, top)`.
- CSS colours: only 6-digit `#RRGGBB` is used so far (the inspector lost the old 4 % transparency); check whether `#RRGGBBAA` parses.
- Box buttons take focus on click, then Enter/Space re-click them: skip focus for buttons or add `node.noFocus`.
- `Ui.frame()` always calls `win.setCursor`: expose a flag so apps can own the cursor.
- An open modal blocks the title bar (drag and caption buttons): let `TitleBar` hit-test outside the modal.

Files to send if these come up: `Ui/Layout/Block.oms`, `Ui/Css/Properties/Property.oms`, `Ui/Css/Properties/Misc.oms`, `Ui/Css/README.md`.

## Open decision

Value / pin-name / serial / tab-name prompts: move to a small Ui panel with a real input (behaviour change, cleaner), or keep the canvas prompt? Default if unanswered: keep canvas in phases 1-3, decide in phase 4.

## To resume in a new chat

1. Clone `https://github.com/omogiscript/cerqts`. Changes can also arrive as a `git apply`-able patch (phase 4 did).
2. The reference above replaces re-reading most library files. No more library files are needed up front; send `Ui/Layout/Block.oms` and the `Css` files only if a layout or CSS bug shows up.
3. Say: "continue UI_PORT_PLAN.md at phase N".
4. Nothing can be compiled in the chat sandbox: build and report compile errors back, and name any library file that needs a fix.
