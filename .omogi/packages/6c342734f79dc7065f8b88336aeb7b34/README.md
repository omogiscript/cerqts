# textkit-oms

Text editing for OmogiScript apps: a drop-in editor widget, plus the headless pieces under it.

```
os pkg add textkit_oms github:omogiscript/textkit-oms
```

```
module TK = import "textkit_oms";

let view: TK.EditorView;
view.init();                                   // once

view.frame(win, pen, x, y, width, height);     // every frame
```

A full program is in `examples/notepad.oms`.

## Using the view

| Do this | With |
|---|---|
| Open / save a file | `view.e.openFile(path)`, `view.e.saveFile(path)` |
| Set / read the text | `view.e.setText(s)`, `view.e.getText()` (free with `TK.freeStr`) |
| Unsaved changes | `view.e.dirty` |
| Light theme | `view.theme = TK.lightTheme();` |
| Options | `lineNumbers`, `statusBar`, `highlight`, `readOnly` |
| Ctrl+S with no file name | `frame` returns `TK.VIEW_NEEDS_PATH` |

Keys are listed at the top of `src/view.oms`.

## Headless

`Editor`, `Doc`, `Term` and `Highlighter` work without the view if you want your own drawing and input.

## Limits

- The view draws non-ASCII characters as `?` and only accepts ASCII typing.
- The module imports `standard/1/Canvas.oms`, so it needs a platform that Canvas supports.
