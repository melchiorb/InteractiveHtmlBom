# PrintBOM

PrintBOM generates self-contained printable assembly BOM sheets for PCB
projects. It keeps board parsing and BOM grouping support, but the output is a
print-first HTML document.

## Supported Inputs

- KiCad PCB files through the KiCad plugin or CLI.
- EasyEDA, Eagle/Fusion, and generic JSON inputs through the existing parser
  layer.
- Optional extra fields from schematic XML/netlist data where supported.

## CLI Usage

```sh
generate_print_bom board.kicad_pcb --no-browser
generate_print_bom board.kicad_pcb --print-mode ungrouped
generate_print_bom board.kicad_pcb --print-sides F
generate_print_bom board.kicad_pcb --name-format "%f_assembly"
```

Headless CLI usage can set `PRINTBOM_NO_DISPLAY=1`.

## Output

The default output is `bom/print_bom.html` next to the source board. The HTML is
self-contained and embeds the print page, renderer, BOM sorting code, and PCB
data.

## License and Credits

Plugin code is licensed under MIT, see `LICENSE`.

`units.py` is borrowed from KiBoM under the MIT license. `svgpath.py` is based on
svgpathtools under the MIT license.
