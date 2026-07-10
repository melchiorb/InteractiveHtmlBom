import os
import sys


plugin = None


if (not os.environ.get('PRINTBOM_CLI_MODE', False) and
    not os.path.basename(sys.argv[0]).startswith('generate_print_bom')):
    try:
        from .ecad.kicad import PrintBOMPlugin
    except ModuleNotFoundError as e:
        if e.name != 'pcbnew':
            raise
    else:
        plugin = PrintBOMPlugin()
        plugin.register()
