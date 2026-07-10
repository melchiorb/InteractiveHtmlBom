# PrintBOM Data Format

Generated HTML embeds two JavaScript objects: `pcbdata` and `config`.

## `pcbdata`

`pcbdata` contains board geometry, printable BOM tables, component field data,
metadata, and parsed font strokes.

Important top-level keys:

- `edges_bbox`: board outline bounds.
- `edges`: edge-cut drawings.
- `drawings.silkscreen` and `drawings.fabrication`: front/back drawing lists.
- `footprints`: footprint bounding boxes, pads, copper drawings, and side.
- `metadata`: title, revision, company, date, and variant.
- `bom`: grouped tables for `both`, `F`, and `B`, plus `skipped` and `fields`.
- `font_data`: parsed stroke glyphs used for board text.

## BOM Rows

A BOM row is an array of reference tuples:

```js
[
  ["R1", 0],
  ["R2", 1]
]
```

The second tuple item is the footprint/component index.

## `config`

```js
config = {
  "highlight_pin1": "none",
  "board_rotation": 0,
  "offset_back_rotation": false,
  "kicad_text_formatting": true,
  "print_bom_mode": "grouped",
  "print_layer_view": "auto",
  "component_sort_order": ["C", "R", "~"],
  "fields": ["Value", "Footprint"]
}
```

`print_bom_mode` is `grouped` or `ungrouped`. `print_layer_view` is `auto`,
`F`, `FB`, or `B`.
