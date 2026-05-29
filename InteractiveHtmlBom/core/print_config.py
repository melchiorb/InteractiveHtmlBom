"""Print-output configuration helpers."""

import json


BOM_MODE_CHOICES = ['grouped', 'ungrouped']
LAYER_VIEW_CHOICES = ['auto', 'F', 'FB', 'B']

DEFAULT_GENERATE_PRINT = True
DEFAULT_BOM_MODE = BOM_MODE_CHOICES[0]
DEFAULT_LAYER_VIEW = LAYER_VIEW_CHOICES[0]
DEFAULT_NAME_FORMAT = 'ibom_print'

HTML_CONFIG_FIELDS = [
    'print_bom_mode',
    'print_layer_view',
    'component_sort_order',
]


def load_from_ini(config, file_config):
    file_config.SetPath('/print')
    config.generate_print = file_config.ReadBool(
        'generate_print', config.generate_print)
    config.print_bom_mode = file_config.Read(
        'print_bom_mode', config.print_bom_mode)
    config.print_layer_view = file_config.Read(
        'print_layer_view', config.print_layer_view)
    config.print_name_format = file_config.Read(
        'print_name_format', config.print_name_format)


def normalize(config):
    if config.print_bom_mode not in config.print_bom_mode_choices:
        config.print_bom_mode = config.print_bom_mode_choices[0]
    if config.print_layer_view not in config.print_layer_view_choices:
        config.print_layer_view = config.print_layer_view_choices[0]


def save(config, file_config):
    file_config.SetPath('/print')
    file_config.WriteBool('generate_print', config.generate_print)
    file_config.Write('print_bom_mode', config.print_bom_mode)
    file_config.Write('print_layer_view', config.print_layer_view)
    file_config.Write('print_name_format', config.print_name_format)


def set_from_dialog(config, dlg):
    config.generate_print = dlg.general.generatePrintCheckbox.IsChecked()
    config.print_bom_mode = config.print_bom_mode_choices[0]
    config.print_layer_view = config.print_layer_view_choices[0]


def transfer_to_dialog(config, dlg):
    dlg.general.generatePrintCheckbox.Value = config.generate_print


def add_options(parser, config_cls):
    parser.add_argument('--generate-print',
                        help='Generate printable assembly sheets in '
                             'addition to the interactive BOM.',
                        action='store_true')
    parser.add_argument('--print-mode',
                        default=config_cls.print_bom_mode,
                        choices=config_cls.print_bom_mode_choices,
                        help='Printable output grouping mode.')
    parser.add_argument('--print-layer-view', '--print-sides',
                        default=config_cls.print_layer_view,
                        choices=config_cls.print_layer_view_choices,
                        help='Board side(s) shown in printable output.')
    parser.add_argument('--print-name-format',
                        default=config_cls.print_name_format,
                        help=config_cls.FILE_NAME_FORMAT_HINT.replace(
                            '%', '%%'))


def set_from_args(config, args):
    config.generate_print = args.generate_print
    config.print_bom_mode = args.print_mode
    config.print_layer_view = args.print_layer_view
    config.print_name_format = args.print_name_format


def get_html_config(config):
    html_config = json.loads(config.get_html_config())
    html_config.update({
        field: getattr(config, field) for field in HTML_CONFIG_FIELDS
    })
    return json.dumps(html_config)
