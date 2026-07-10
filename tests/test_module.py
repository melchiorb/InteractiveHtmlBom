import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PrintBOM.core.config import Config
from PrintBOM.core import print_bom
from PrintBOM.ecad.common import Component


def test_package_import_headless(monkeypatch):
    monkeypatch.setenv("PRINTBOM_CLI_MODE", "1")
    __import__("PrintBOM")


def test_config_defaults_are_print_only():
    config = Config("v0", ".")

    assert config.bom_name_format == "print_bom"
    assert config.print_bom_mode == "grouped"
    assert config.print_layer_view == "auto"
    assert not hasattr(config, "generate_print")
    assert not hasattr(config, "dark_mode")
    assert not hasattr(config, "checkboxes")
    assert not hasattr(config, "show_pads")
    assert not hasattr(config, "show_fabrication")
    assert not hasattr(config, "show_silkscreen")


def test_cli_help_exposes_print_options_only():
    env = os.environ.copy()
    env["PRINTBOM_CLI_MODE"] = "1"
    env["PRINTBOM_NO_DISPLAY"] = "1"
    result = subprocess.run(
        [sys.executable, "PrintBOM/generate_print_bom.py", "--help"],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )

    assert "--print-mode" in result.stdout
    assert "--print-layer-view" in result.stdout
    assert "--generate-print" not in result.stdout
    assert "--dark-mode" not in result.stdout
    assert "--checkboxes" not in result.stdout
    assert "--hide-pads" not in result.stdout
    assert "--show-fabrication" not in result.stdout
    assert "--hide-silkscreen" not in result.stdout
    assert "--include-tracks" not in result.stdout


def test_generate_bom_groups_and_filters_components():
    config = Config("v0", ".")
    components = [
        Component("R1", "10k", "0603", "F"),
        Component("R2", "10k", "0603", "B"),
        Component("C1", "100n", "0603", "F"),
        Component("MH1", "", "MountingHole", "F", "Virtual"),
    ]

    bom = print_bom.generate_bom(components, config)

    assert len(bom["both"]) == 2
    assert [ref for ref, _ in bom["both"][0]] == ["C1"]
    assert [ref for ref, _ in bom["both"][1]] == ["R1", "R2"]
    assert [ref for ref, _ in bom["F"][1]] == ["R1"]
    assert [ref for ref, _ in bom["B"][0]] == ["R2"]
    assert bom["skipped"] == [3]


def test_generate_file_embeds_print_assets_only():
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmpdir:
        config = Config("v0", tmpdir)
        config.bom_dest_dir = tmpdir
        config.compression = False
        print_bom.log = print_bom.Logger(cli=True)
        pcbdata = {
            "edges_bbox": {"minx": 0, "miny": 0, "maxx": 10, "maxy": 10},
            "edges": [],
            "drawings": {"silkscreen": {"F": [], "B": []},
                         "fabrication": {"F": [], "B": []}},
            "footprints": [],
            "metadata": {
                "title": "Example",
                "revision": "",
                "company": "",
                "date": "2026-01-01",
                "variant": "",
            },
            "bom": {
                "both": [],
                "F": [],
                "B": [],
                "skipped": [],
                "fields": {},
            },
            "font_data": {},
        }

        path = print_bom.generate_file(tmpdir, "board.kicad_pcb",
                                       pcbdata, config)
        html = open(path, encoding="utf-8").read()

    assert "Printable assembly sheet generation" in html
    assert "///PRINTJS///" not in html
    assert "///RENDERJS///" not in html
    assert "ibom" + ".html" not in html
    assert "split" + ".js" not in html
    assert "table-util" + ".js" not in html
