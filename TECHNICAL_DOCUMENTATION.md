# InteractiveHtmlBom Technical Documentation

This document describes how the plugin works today and records the main
maintenance risks, strengths, and expansion points. It is based on the current
repository structure and code paths in this checkout.

## Executive Summary

InteractiveHtmlBom generates a self-contained HTML bill of materials with an
interactive board rendering. The KiCad plugin path reads the active `pcbnew`
board, extracts board geometry and component metadata, derives grouped and
ungrouped BOM tables, then injects JSON data and static JavaScript/CSS into a
single HTML file. The same core generator can also be driven by a CLI and by
other ECAD parsers for EasyEDA, Fusion/Eagle, and a generic JSON format.

The strongest parts of the tool are its offline output, mature KiCad API
compatibility handling, configurable BOM grouping, and broad renderer support
for pads, drawings, text, tracks, zones, nets, DNP components, and variants.
The weakest parts are test coverage, import-time coupling to KiCad/wxPython,
large monolithic parser/viewer modules, inconsistent error handling, and the
lack of automated validation for generated data and browser behavior.

## Repository Map

| Path | Purpose |
| --- | --- |
| `__init__.py` | Top-level package entry point used by KiCad plugin loading; imports `InteractiveHtmlBom.plugin`. |
| `InteractiveHtmlBom/__init__.py` | Registers the KiCad `ActionPlugin` unless running in CLI mode; also contains toolbar fallback logic for older KiCad builds. |
| `InteractiveHtmlBom/generate_interactive_bom.py` | CLI entry point exposed as `generate_interactive_bom` in `pyproject.toml`. |
| `InteractiveHtmlBom/ecad/kicad.py` | KiCad parser and plugin class. This is the main KiCad integration module. |
| `InteractiveHtmlBom/ecad/*.py` | Parser abstraction and non-KiCad parsers. |
| `InteractiveHtmlBom/ecad/kicad_extra/*.py` | Extra field parsers for KiCad netlist and XML schematic data. |
| `InteractiveHtmlBom/core/config.py` | Shared GUI/CLI configuration defaults, persistence, argument parsing, and HTML config serialization. |
| `InteractiveHtmlBom/core/ibom.py` | BOM generation, output file generation, template embedding, and top-level generation orchestration. |
| `InteractiveHtmlBom/dialog/*.py` | wxPython settings dialog. `dialog_base.py` is generated from `settings_dialog.fbp`; `settings_dialog.py` adds behavior. |
| `InteractiveHtmlBom/web/*` | Static HTML, CSS, and JavaScript embedded into the generated BOM page. |
| `DATAFORMAT.md` | Human-readable description of the `pcbdata` object injected into the generated page. |
| `InteractiveHtmlBom/ecad/schema/genericjsonpcbdata_v1.schema` | JSON schema for generic JSON inputs. |
| `.github/workflows/ci.yml` | CI test workflow using KiCad 8.0 and 9.0 containers. |
| `tests/test_module.py` | Current test coverage: import smoke test only. |
| `make_release.py` | Manual release packaging helper; it expects `releases/resources` and `releases/metadata.json`, which are not present in this checkout. |

## Runtime Entry Points

### KiCad Plugin Path

KiCad loads the repository-level `__init__.py`, which imports the inner
`InteractiveHtmlBom` package and re-exports its optional `plugin` object.
`InteractiveHtmlBom/__init__.py` then:

1. Skips plugin registration when `INTERACTIVE_HTML_BOM_CLI_MODE` is set or the
   current executable starts with `generate_interactive_bom`.
2. Imports `InteractiveHtmlBom.ecad.kicad.InteractiveHtmlBomPlugin`.
3. Instantiates and registers the KiCad `pcbnew.ActionPlugin`.
4. Starts a wx toolbar-button fallback thread on non-Linux platforms when the
   current KiCad API does not expose toolbar icon support.

When the user runs the plugin from KiCad:

1. `InteractiveHtmlBomPlugin.Run()` gets the active board with
   `pcbnew.GetBoard()`.
2. It refuses to run until the board has been saved.
3. It creates `Config(version, board_directory)`.
4. It copies the active KiCad board variant into `config.kicad_variant` when the
   KiCad API supports variants.
5. It creates `PcbnewParser(pcb_file_name, config, logger, board)`.
6. It calls `core.ibom.run_with_dialog(parser, config, logger)`.

### CLI Path

The console entry point is configured in `pyproject.toml`:

```toml
[project.scripts]
generate_interactive_bom = "InteractiveHtmlBom.generate_interactive_bom:main"
```

`generate_interactive_bom.py`:

1. Handles direct source-tree execution by adding the repository parent to
   `sys.path` and setting `__package__`.
2. Initializes wxPython when display mode is needed and available.
3. Builds an `argparse.ArgumentParser`.
4. Adds all supported CLI options through `Config.add_options(...)`.
5. Selects an ECAD parser with `ecad.get_parser_by_extension(...)`.
6. Runs either the settings dialog (`--show-dialog`) or headless generation.

For headless use, set `INTERACTIVE_HTML_BOM_NO_DISPLAY=1` and pass `--no-browser`
if the environment cannot open a browser.

### Common Generation Path

Both GUI and CLI paths converge in `core.ibom.main(parser, config, logger)`:

```mermaid
flowchart TD
  A[KiCad plugin or CLI] --> B[Create Config]
  B --> C[Create EcadParser]
  C --> D[parser.parse]
  D --> E[pcbdata + Component list]
  E --> F[generate_bom]
  F --> G[pcbdata.bom + ibom_version]
  G --> H[generate_file]
  H --> I[Self-contained HTML file]
  I --> J[Open browser when enabled]
```

The parser creates board data and component records. `generate_bom` computes the
BOM tables. `generate_file` embeds config, `pcbdata`, CSS, JavaScript libraries,
and optional user customizations into `web/ibom.html`.

## Core Data Contracts

### `EcadParser`

`InteractiveHtmlBom/ecad/common.py` defines the parser contract:

```python
class EcadParser(object):
    def parse(self):
        # returns (pcbdata, components)
        pass
```

Every parser must return:

- `pcbdata`: a dictionary following `DATAFORMAT.md`.
- `components`: a list of `Component` objects. The list index must correspond
  to the same component's footprint index in `pcbdata["footprints"]`.

This index alignment is critical because the generated BOM rows store component
IDs, not full component objects.

### `Component`

`Component` is a lightweight data object with:

- `ref`: reference designator, for example `R12`.
- `val`: component value.
- `footprint`: footprint name.
- `layer`: `F` or `B`.
- `attr`: currently used to mark virtual/excluded components.
- `extra_fields`: schematic, PCB, or source-specific extra metadata.

Maintenance note: `Component.__init__` currently uses `{}` as the default value
for `extra_fields`. That mutable default should be changed to `None` and
converted inside the constructor.

### `pcbdata`

The injected `pcbdata` object contains:

- Board edge bounding box and edge drawings.
- Silkscreen and fabrication drawings by side.
- Footprints with bounding boxes, pads, drawings, and layer.
- Optional tracks, zones, and nets.
- Metadata from the board title block or input file.
- BOM data generated by `core.ibom.generate_bom`.
- Font stroke data needed by the JavaScript renderer.
- `ibom_version` added by `core.ibom.main`.

`DATAFORMAT.md` documents the shape expected by the browser. The generic JSON
parser has a schema, but KiCad-generated `pcbdata` is not automatically
validated against that schema or a generated-output schema today.

## Configuration Model

`core.config.Config` is shared by the GUI, CLI, generator, and generated HTML.
It stores defaults as class attributes and copies values onto instances during
load or argument parsing.

Configuration groups:

- HTML defaults: dark mode, layer visibility, pin-1 highlighting, board
  rotation, checkboxes, default BOM layout, default layer view, compression,
  and browser launch.
- General settings: destination directory, output file naming, component sort
  order, reference blacklist, virtual/empty-value filtering, tracks, and nets.
- Field settings: extra data file, shown fields, grouping fields, case
  normalization, variant include/exclude lists, and DNP field.

Persistence:

- Local config: `ibom.config.ini` in the board directory.
- Global config: `InteractiveHtmlBom/config.ini`.
- Both are read and written through `wx.FileConfig`, so config persistence is
  tied to wxPython.

CLI configuration:

- `Config.add_options(...)` declares supported flags.
- `Config.set_from_args(...)` maps argparse values into config fields.

Generated-page configuration:

- `Config.get_html_config()` serializes the subset listed in
  `Config.html_config_fields`.
- `config.fields` is added from `Config.show_fields`.
- The browser uses this object as the initial default state, then merges stored
  per-board user preferences from `localStorage` or `sessionStorage`.

## KiCad Parser

`InteractiveHtmlBom/ecad/kicad.py` is the largest and most important module. It
does three jobs at once:

1. KiCad plugin registration through `InteractiveHtmlBomPlugin`.
2. KiCad board parsing through `PcbnewParser`.
3. KiCad API compatibility handling across versions.

### Version Compatibility Strategy

The parser detects KiCad capabilities primarily with `hasattr(...)`, plus a
parsed `pcbnew.Version()` value. This lets the code support renamed classes and
methods such as `GetModules` versus `GetFootprints`, `MODULE` versus
`FOOTPRINT`, old and new pad APIs, DNP/variant APIs, and different text/shape
APIs.

This strategy has worked well for broad compatibility, but it spreads version
branches through the parser and makes behavior hard to test without KiCad
fixtures for each supported version.

### Extra Fields and Variants

Extra fields can come from:

- The PCB file itself, using footprint properties/fields.
- KiCad XML BOM data.
- KiCad netlist S-expression data.

`PcbnewParser.get_footprint_fields(...)` also maps KiCad DNP and variant state
into extra fields. DNP is represented as `kicad_dnp = "DNP"` when available.
Variant-specific field values and DNP state are queried when the KiCad API
supports board variants.

If the BOM needs extra fields and no file was supplied, the parser assumes the
PCB file is the extra data source and warns the user.

### Geometry Extraction

The KiCad parser extracts:

- Edge cuts from board drawings and footprint graphical items.
- Silkscreen and fabrication layer drawings.
- Text as either segment paths, polygon outlines, or newstroke text data.
- Footprint bounding boxes and copper drawings.
- Pads, including through-hole, SMD, custom, trapezoid, roundrect, chamfered
  rectangle, pad offsets, drill sizes, and optional net names.
- Tracks, vias, arcs, zones, and optional nets when requested.

Coordinates are normalized from KiCad internal units to millimeters by
multiplying by `1e-6`. Angles are normalized to degrees.

The KiCad generation path requires an Edge.Cuts outline. If no edge bounding box
can be computed, generation fails with a user-facing error.

## BOM Generation

`core.ibom.generate_bom(pcb_footprints, config)` is the central BOM algorithm.
It operates on the parser's `Component` list and the user's config.

### Skip Rules

Components can be skipped when:

- Their reference exactly matches `component_blacklist`.
- Their reference prefix matches a wildcard entry such as `MH*`.
- Empty values are blacklisted and the value is empty or `~`.
- Virtual/excluded components are blacklisted.
- The configured DNP field is present and non-empty.
- The configured variant whitelist or blacklist excludes the component.

Skipped components remain in `pcbdata["footprints"]` but their indices are
recorded in `pcbdata["bom"]["skipped"]`. The viewer can still outline skipped
components when DNP outline rendering is enabled.

### Grouping and Sorting

The algorithm:

1. Walks components in footprint order.
2. Builds display fields according to `config.show_fields`.
3. Builds a grouping key from `config.group_fields`.
4. Normalizes values with `core.units.componentValue(...)` when grouping by
   `Value`.
5. Includes footprint attributes when grouping by `Footprint`.
6. Converts fully numeric extra-field columns to integers for natural sorting.
7. Sorts references naturally inside each BOM row.
8. Sorts BOM rows by configured reference-prefix order, descending quantity,
   and first reference.
9. Produces `both`, `F`, and `B` views.

The result shape is:

```python
{
    "both": [[("R1", 0), ("R2", 1)], ...],
    "F": [...],
    "B": [...],
    "skipped": [component_index, ...],
    "fields": {
        component_index: [shown_field_1, shown_field_2, ...]
    }
}
```

## HTML Output Pipeline

`core.ibom.generate_file(...)` builds a single output HTML file.

Output naming:

- Destination defaults to `bom/` relative to the PCB file directory.
- Name defaults to `ibom.html`.
- `process_substitutions(...)` supports `%f`, `%p`, `%c`, `%r`, `%v`, `%V`,
  `%d`, `%D`, and `%T`.
- Illegal filename characters are replaced with `_`.

Template embedding:

- `web/ibom.html` contains placeholders such as `///CSS///`,
  `///CONFIG///`, and `///PCBDATA///`.
- `generate_file` replaces placeholders with local file contents.
- Optional customization files are supported by looking for `user.css`,
  `user.js`, `userheader.html`, and `userfooter.html` next to the web assets.
  Missing files are silently replaced with empty strings.

Data embedding:

- `get_pcbdata_javascript(...)` JSON-serializes `pcbdata` after rounding
  floats to 6 decimal places.
- When compression is enabled, it embeds LZString-compressed base64 data and
  emits JavaScript that decompresses it at page load.
- When compression is disabled, it directly emits `var pcbdata = ...`.

The generated file has no runtime server or internet dependency.

### Printable Assembly Output

The generator can also produce a companion printable assembly sheet HTML file.
This is controlled by `Config.generate_print` and exposed on the CLI as
`--generate-print`. The default print file name format is `ibom_print`, so the
default output is `ibom_print.html` in the same destination directory as the
interactive BOM.

The KiCad dialog intentionally exposes only a checkbox for this output. Dialog
generation defaults to grouped BOM rows and component-side rendering; side,
orientation, and color choices are adjusted in the generated HTML instead.

Related CLI options:

```powershell
generate_interactive_bom board.kicad_pcb --generate-print --no-browser
generate_interactive_bom board.kicad_pcb --generate-print --print-mode ungrouped
generate_interactive_bom board.kicad_pcb --generate-print --print-sides F
generate_interactive_bom board.kicad_pcb --generate-print --print-name-format "%f_assembly"
```

Related config fields:

- `generate_print`: enables the companion print file; defaults to enabled in
  the KiCad dialog path.
- `print_bom_mode`: `grouped` for one page per BOM row, or `ungrouped` for one
  page per physical component.
- `print_layer_view`: `auto`, `F`, `B`, or `FB`; defaults to `auto`, which
  renders each page on the side that contains the selected component(s).
- `print_name_format`: output file name format using the same substitutions as
  the main BOM file.

The print page uses:

- `core/print_output.py`: companion HTML file generation.
- `core/print_config.py`: print-only config, CLI, dialog, and HTML config hooks.
- `dialog/print_settings.py`: print controls injected into the settings dialog.
- `web/print.html`: static document shell.
- `web/print.css`: screen and print layout.
- `web/print-sort.js`: printable BOM ordering by reference type and value.
- `web/print.js`: page construction and per-page canvas rendering.
- `web/render.js`: existing board drawing and highlight functions.

The print renderer reuses the existing `pcbdata` and `pcbdata.bom` structures.
For each printable row it shows a compact header with references, quantity,
value, and the footprint value as an unlabeled subtitle, plus one or two
full-board canvas views with the row's component indices highlighted. The
per-page number includes the project title so printed pages remain identifiable
when the document-level title is hidden. This keeps parser and BOM grouping
behavior aligned with the interactive output.

For low-ink printing, the print renderer does not use the normal full-board
background pass. It draws the board outline and non-selected footprint pads as
thin pin outlines without text, tracks, zones, or footprint bounding boxes, then
renders the selected row's components fully on the highlight layer, including
their footprint drawings, text, and filled pads. Selected pads are forced on for
print output even when the normal interactive viewer defaults hide pads.
Selection emphasis uses high-contrast dashed callouts instead of translucent
filled highlight boxes.

The generated print file also includes a small screen-only controls bar. These
controls are hidden by `@media print` and let the user choose:

- Front, back, or both board sides.
- Component-side rendering, which chooses front/back/both per printable row.
- Automatic, portrait, or landscape page orientation. Automatic mode uses
  portrait for single-side output and landscape when any page needs both sides.
- Black-and-white or color rendering. Black-and-white is the default; selected
  parts are additionally outlined with high-contrast dashed callouts so the
  sheets remain usable on monochrome printers.

The print CSS constrains each BOM entry to one physical page and lets the board
canvas fill the remaining page space after the title and component data table.
This avoids the screen preview's taller canvas dimensions from spilling into
additional printed pages.

## Browser Viewer

The generated page is a static JavaScript application.

Major files:

- `web/ibom.html`: DOM shell, controls, table, and layered canvases.
- `web/ibom.css`: static styling and icon data URLs.
- `web/ibom.js`: BOM table population, filtering, row highlighting, layout
  switching, netlist mode, statistics, and UI controls.
- `web/render.js`: canvas rendering, transforms, hit testing, zoom/pan, board
  rotation, net rendering, and image export support.
- `web/table-util.js`: table resizing/reordering behavior.
- `web/util.js`: storage, CSV/TXT/clipboard export, image export, settings
  import/export, value parsing, defaults, and event callbacks.

Startup:

```javascript
window.onload = function (e) {
  initRender();
  initStorage();
  initDefaults();
  initUtils();
  prepCheckboxes();
  populateBomTable();
  populateMetadata();
  setBomHandlers();
  resizeAll();
  EventHandler.emit(IBOM_EVENT_TYPES.ALL, null);
};
```

Viewer state is mostly held in globals. Per-board preferences are stored under
a prefix based on `pcbdata.metadata.title` and `pcbdata.metadata.revision`.

Customization hooks:

- `user.css`, `user.js`, `userheader.html`, and `userfooter.html` can be
  embedded.
- `EventHandler` and `IBOM_EVENT_TYPES` provide a lightweight callback system.

## Non-KiCad Parsers

The architecture supports more than the KiCad plugin:

- `EasyEdaParser` parses EasyEDA JSON exports.
- `FusionEagleParser` parses Fusion/Eagle `.brd` and `.fbrd` files.
- `GenericJsonParser` validates an external JSON format and maps it into the
  common `pcbdata` and `Component` contracts.

`ecad.get_parser_by_extension(...)` selects parsers by file extension:

- `.kicad_pcb` -> KiCad
- `.json` -> generic JSON when the root contains `pcbdata`, otherwise EasyEDA
- `.fbrd` and `.brd` -> Fusion/Eagle

Adding new source formats should reuse the `EcadParser` contract and keep the
browser-facing output aligned with `DATAFORMAT.md`.

## Strengths

- Self-contained HTML output: easy to archive, share, host, or attach to build
  documentation without a server.
- Practical KiCad integration: supports both plugin and CLI entry points.
- Broad KiCad API compatibility: extensive `hasattr` branching keeps the parser
  working across multiple KiCad generations.
- Rich board rendering: supports board edges, silkscreen, fabrication, pads,
  footprint drawings, text, tracks, zones, nets, pin-1 highlighting, DNP
  outlines, and board rotation.
- Flexible BOM grouping: users can choose visible fields, grouping fields,
  sort order, reference blacklists, DNP rules, and variant filters.
- Extra field support: schematic XML, netlist, PCB footprint properties, and
  variant-aware KiCad fields are all supported.
- Good offline browser features: table filtering, reference lookup, checkbox
  state, CSV/TXT/clipboard export, image export, settings import/export, and
  local persistence.
- Parser abstraction exists: non-KiCad formats already prove the data contract
  can support more ECAD sources.
- Generic JSON schema exists for external integrations.
- CI runs inside KiCad containers for KiCad 8.0 and 9.0, which is the right
  foundation for plugin compatibility testing.

## Weaknesses and Risks

- Test coverage is extremely thin. The current test suite only imports the
  package. Core BOM logic, config parsing, parser behavior, generated HTML, and
  viewer interactions are not covered.
- Importing the package has side effects. The normal package import path can
  register the KiCad plugin and import `pcbnew`, which makes local testing and
  reuse outside KiCad harder.
- KiCad parsing is monolithic. `ecad/kicad.py` mixes plugin wiring, board
  loading, API compatibility, geometry parsing, field parsing, and data
  assembly in one large file.
- Error handling is inconsistent. Some paths raise `ParsingException`, some log
  and return `(None, None)`, and some return `None` for optional parser data.
  This complicates callers and tests.
- The data contract is not enforced for generated KiCad output. `DATAFORMAT.md`
  describes the shape, and generic JSON inputs are validated, but generated
  KiCad `pcbdata` is not schema-checked in tests.
- Browser code is global-state JavaScript. This keeps deployment simple but
  makes regression testing, refactoring, and feature isolation harder.
- Browser text insertion uses `innerHTML` in several places. Board metadata and
  fields are normally local trusted project data, but generated HTML can execute
  embedded markup if untrusted PCB metadata is opened.
- Large boards can produce very large HTML files. Tracks, zones, custom pads,
  and font/path data are embedded wholesale, then optionally compressed as one
  large string.
- Config persistence depends on wxPython. Even though headless generation can
  avoid creating a wx app, config file read/write is tied to `wx.FileConfig`.
- `Component` uses a mutable default dict for `extra_fields`.
- `PcbnewParser.parse()` relies on dict insertion order when using
  `fields_by_index.values()` for extra fields. Python 3.7+ preserves order, but
  explicit index-based lookup would be clearer and safer.
- Release workflows are split. GitHub Actions publishes PyPI packages, while
  `make_release.py` documents additional KiCad package-manager zip generation
  using files absent from this checkout.
- `dialog_base.py` is generated code, but the regeneration workflow is not
  documented near the dialog code.
- Optional user customization files are silently ignored when absent. This is
  convenient, but it can hide misnamed custom files.

## Recommended Improvement Roadmap

### 1. Build a Real Test Foundation

Start with low-dependency unit tests:

- `skip_component`: blacklist, virtual, empty value, DNP, variant whitelist, and
  variant blacklist behavior.
- `generate_bom`: grouping by value/footprint/extra fields, natural sorting,
  numeric extra-field sorting, front/back filtering, and skipped IDs.
- `process_substitutions`: metadata substitutions and filename sanitization.
- `Config._split` and `Config._join`: escaped commas and empty values.
- `round_floats` and `get_pcbdata_javascript`: stable serialization and
  compression on/off.

Then add parser and output tests:

- Golden tests for generic JSON input because it can run without KiCad.
- KiCad fixture tests inside the existing KiCad container CI matrix.
- Schema or contract validation for parser output.
- Browser smoke tests that open generated HTML and verify table rows, canvas
  rendering, filtering, highlighting, and settings import/export.

### 2. Decouple Imports and Runtime Modes

Make package import cheap and side-effect free:

- Move KiCad plugin registration into a clearly named module used only by KiCad.
- Keep CLI imports from importing `pcbnew` until a KiCad parser is actually
  selected.
- Replace environment-name detection with an explicit CLI/plugin entry point
  boundary.

This would make local tests, packaging, and reuse of core modules easier.

### 3. Split `ecad/kicad.py`

Break the KiCad parser into focused modules:

- `kicad/plugin.py`: `ActionPlugin` registration and Run handling.
- `kicad/parser.py`: top-level `PcbnewParser`.
- `kicad/compat.py`: KiCad version/API adapters.
- `kicad/geometry.py`: drawings, text, pads, tracks, zones, bounding boxes.
- `kicad/fields.py`: extra fields, variants, DNP, schematic data lookup.

Keep public behavior the same while moving code behind tests. The first step
can be purely internal extraction.

### 4. Make Data Shapes Explicit

Introduce typed data objects or typed dictionaries for:

- `Component`
- `ExtraFieldData`
- Footprint data
- Pad data
- Drawing data
- BOM output

Then validate generated output against a schema or a Python contract test. This
will make future renderer and parser changes safer.

### 5. Harden Browser Rendering

Priorities:

- Replace direct metadata/field `innerHTML` assignments with `textContent`
  unless markup is intentionally supported.
- Add browser-level regression tests with representative generated HTML.
- Document and version `EventHandler` customization hooks.
- Consider splitting web code into modules while preserving a bundled
  single-file output.

### 6. Improve Large-Board Performance

Potential options:

- Emit optional external JSON next to HTML for very large boards.
- Add a "geometry detail" or "no copper" preset to reduce tracks/zones/custom
  pad payloads.
- Cache parsed paths and pad geometry earlier.
- Defer net and zone rendering until those layers are enabled.
- Add generated file size and parse/render timing to debug output.

### 7. Clarify Packaging

Document the intended release artifacts:

- PyPI package built by `hatch build`.
- KiCad package-manager archive, if still supported.
- Manual plugin zip.

If `make_release.py` remains the KiCad package helper, restore or document the
expected `releases/resources` and `releases/metadata.json` inputs.

## How to Extend the Tool

### Add a New ECAD Parser

1. Create a parser class that extends `EcadParser`.
2. Implement `parse()` and return `(pcbdata, components)`.
3. Keep `components[i]` aligned with `pcbdata["footprints"][i]`.
4. Implement extra field methods if the source format supports them:
   `get_extra_field_data`, `latest_extra_data`, and `extra_data_file_filter`.
5. Update `ecad.get_parser_by_extension(...)`.
6. Add fixtures and output validation tests.
7. Update `README.md` and this document.

### Add a New Config Option

1. Add the default to `Config`.
2. If the generated HTML needs it, add the field name to
   `Config.html_config_fields`.
3. Add CLI support in `Config.add_options(...)` and `Config.set_from_args(...)`.
4. Add INI load/save support in `load_from_ini()` and `save()`.
5. Add dialog controls in `settings_dialog.fbp`, regenerate
   `dialog/dialog_base.py`, then wire behavior in `dialog/settings_dialog.py`.
6. Use the option in Python generation or JavaScript viewer code.
7. Add tests for CLI mapping and behavior.

### Add a New Renderer Feature

1. Extend `DATAFORMAT.md` first.
2. Update parsers to emit the new data.
3. Update the generic JSON schema when the feature should be source-format
   portable.
4. Update `render.js` and/or `ibom.js`.
5. Add a generated HTML/browser regression test.

### Add a New BOM Rule

1. Decide whether the rule belongs in component skipping, grouping, sorting, or
   browser display.
2. Add config fields if user-controlled.
3. Update `skip_component(...)` or `generate_bom(...)`.
4. Ensure `pcbdata["bom"]["skipped"]`, front/back tables, and ungrouped/grouped
   views still agree.
5. Add focused unit tests with small synthetic `Component` objects.

## Development Notes

Useful commands:

```powershell
# Run local tests when KiCad/wxPython dependencies are available.
pytest -q

# Run headless CLI generation from an installed/source checkout.
$env:INTERACTIVE_HTML_BOM_NO_DISPLAY = "1"
generate_interactive_bom path\to\board.kicad_pcb --no-browser
```

CI currently runs:

```bash
hatch -v run pytest -vv tests
```

inside KiCad Docker containers for KiCad 8.0 and 9.0.

### Windows KiCad 10 Notes

KiCad 10 for Windows installs a Python 3.11 runtime next to the KiCad
executables, for example:

```powershell
C:\Program Files\KiCad\10.0\bin\python.exe
C:\Program Files\KiCad\10.0\bin\pcbnew.exe
C:\Program Files\KiCad\10.0\bin\Lib\site-packages\pcbnew.py
C:\Program Files\KiCad\10.0\bin\Lib\site-packages\_pcbnew.pyd
```

Use KiCad's Python when testing code that imports `pcbnew`:

```powershell
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -c "import pcbnew; print(pcbnew.Version())"
& 'C:\Program Files\KiCad\10.0\bin\python.exe' .\InteractiveHtmlBom\generate_interactive_bom.py --help
```

A normal venv created with a different Python version cannot load
`_pcbnew.pyd`. For example, a Python 3.12 venv will find `pcbnew.py` if
`PYTHONPATH` points at KiCad, but it will fail to load the KiCad Python 3.11
extension module. Create any KiCad-specific local test environment from
KiCad's `python.exe`, or run the CLI script directly with KiCad's interpreter.

One working local setup is:

```powershell
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -m venv --system-site-packages .venv-kicad
$env:PATH = 'C:\Program Files\KiCad\10.0\bin;' + $env:PATH
.\.venv-kicad\Scripts\python.exe -m pip install pytest jsonschema hatchling editables
.\.venv-kicad\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation
```

Use the same KiCad `PATH` prefix when invoking commands that import `pcbnew`:

```powershell
$env:PATH = 'C:\Program Files\KiCad\10.0\bin;' + $env:PATH
$env:INTERACTIVE_HTML_BOM_CLI_MODE = '1'
.\.venv-kicad\Scripts\python.exe -m pytest -q tests -p no:cacheprovider
.\.venv-kicad\Scripts\generate_interactive_bom.exe --version
```

Also note that importing the top-level package outside the KiCad application
can call `ActionPlugin.register()` and trigger KiCad assertions. The CLI script
path avoids this by suppressing plugin registration.

## High-Value Next Tasks

1. Add unit tests for `core.ibom.generate_bom`, `skip_component`, and
   `process_substitutions`.
2. Fix `Component(extra_fields={})`.
3. Make package import side-effect free outside KiCad plugin loading.
4. Add a small generic JSON fixture and validate generated BOM output.
5. Add a minimal browser smoke test for generated HTML.
6. Split `ecad/kicad.py` only after tests cover current behavior.
7. Replace unsafe `innerHTML` insertions for metadata and field text.
