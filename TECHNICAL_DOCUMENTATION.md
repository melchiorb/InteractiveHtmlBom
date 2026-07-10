# PrintBOM Technical Documentation

PrintBOM is a print-only PCB assembly BOM generator. It parses board data,
groups components into BOM rows, embeds that data into a self-contained HTML
print document, and optionally opens the generated file.

## Main Surfaces

| Path | Purpose |
| --- | --- |
| `PrintBOM/generate_print_bom.py` | CLI entry point exposed as `generate_print_bom`. |
| `PrintBOM/__init__.py` | KiCad plugin registration, skipped for CLI mode or when `pcbnew` is unavailable. |
| `PrintBOM/ecad/*` | KiCad, EasyEDA, Eagle/Fusion, and generic JSON parsers. |
| `PrintBOM/core/config.py` | Print-only CLI/dialog/config persistence. |
| `PrintBOM/core/print_bom.py` | BOM grouping, HTML embedding, and generation orchestration. |
| `PrintBOM/dialog/*` | wxPython settings dialog with General, BOM, and Fields tabs. |
| `PrintBOM/web/*` | Print HTML, CSS, renderer, sort helpers, and page script. |

## Generation Flow

1. CLI or KiCad plugin creates a parser and `Config`.
2. Parser returns `pcbdata` and component metadata.
3. `core.print_bom.generate_bom` builds grouped, front-only, back-only, and
   skipped-component tables.
4. `core.print_bom.generate_file` embeds `print.html`, `print.css`,
   `render.js`, `print-sort.js`, `print.js`, optional `lz-string.js`, config,
   and PCB data into one HTML file.
5. The generated file is opened when `open_browser` is enabled.

## Configuration

Local config is `printbom.config.ini` next to the board. Global config is
`PrintBOM/config.ini`.

The public CLI options are print-focused:

- `--print-mode grouped|ungrouped`
- `--print-layer-view` / `--print-sides auto|F|FB|B`
- `--highlight-pin1 none|all`
- `--board-rotation`, `--offset-back-rotation`
- `--dest-dir`, `--name-format`
- BOM sorting, blacklist, field, variant, and DNP options

The old companion-output flag, layout options, checkbox state, dark mode, table
export, netlist mode, and user HTML/JS/CSS hooks are intentionally removed.

## Web Runtime

The generated page uses only:

- `print.html`
- `print.css`
- `render.js`
- `print-sort.js`
- `print.js`
- `lz-string.js` when compression is enabled

`render.js` contains drawing and scaling helpers only; pointer interaction,
split panes, table reordering, storage-backed checklist state, and image export
are no longer part of the runtime.

## Test Commands

```sh
pytest -q tests
python -m compileall PrintBOM tests
python PrintBOM/generate_print_bom.py --help
rg -n "<stale legacy identifiers>"
```
