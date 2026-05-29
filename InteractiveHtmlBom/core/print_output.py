"""Printable assembly sheet generation."""

from __future__ import absolute_import

import io
import os

from . import print_config
from .ibom import get_pcbdata_javascript, process_substitutions


def get_file_content(file_name):
    path = os.path.join(os.path.dirname(__file__), "..", "web", file_name)
    if not os.path.exists(path):
        return ""
    with io.open(path, 'r', encoding='utf-8') as f:
        return f.read()


def generate_print_file(pcb_file_dir, pcb_file_name, pcbdata, config, log):
    if os.path.isabs(config.bom_dest_dir):
        bom_file_dir = config.bom_dest_dir
    else:
        bom_file_dir = os.path.join(pcb_file_dir, config.bom_dest_dir)
    bom_file_name = process_substitutions(
        config.print_name_format, pcb_file_name, pcbdata['metadata'])
    bom_file_name = os.path.join(bom_file_dir, bom_file_name)
    bom_file_dir = os.path.dirname(bom_file_name)
    if not os.path.isdir(bom_file_dir):
        os.makedirs(bom_file_dir)
    pcbdata_js = get_pcbdata_javascript(pcbdata, config.compression)
    config_js = "var config = " + print_config.get_html_config(config)
    html = get_file_content("print.html")
    html = html.replace('///PRINTCSS///', get_file_content('print.css'))
    html = html.replace('///LZ-STRING///',
                        get_file_content('lz-string.js')
                        if config.compression else '')
    html = html.replace('///CONFIG///', config_js)
    html = html.replace('///RENDERJS///', get_file_content('render.js'))
    html = html.replace('///PRINTSORTJS///',
                        get_file_content('print-sort.js'))
    html = html.replace('///PRINTJS///', get_file_content('print.js'))
    # Replace pcbdata last for better performance.
    html = html.replace('///PCBDATA///', pcbdata_js)

    with io.open(bom_file_name, 'wt', encoding='utf-8') as bom:
        bom.write(html)

    log.info("Created printable file %s", bom_file_name)
    return bom_file_name
