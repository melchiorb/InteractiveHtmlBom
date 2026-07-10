"""PrintBOM configuration."""

import json
import os
import re

from ..compat import get_wx


class Config:
    FILE_NAME_FORMAT_HINT = (
        'Output file name format supports substitutions:\n'
        '\n'
        '    %f : original pcb file name without extension.\n'
        '    %p : pcb/project title from pcb metadata.\n'
        '    %c : company from pcb metadata.\n'
        '    %r : revision from pcb metadata.\n'
        '    %v : pcb variant.\n'
        '    %V : pcb variant or \'default\', if empty.\n'
        '    %d : pcb date from metadata if available, '
        'file modification date otherwise.\n'
        '    %D : bom generation date.\n'
        '    %T : bom generation time.\n'
        '\n'
        'Extension .html will be added automatically.'
    )

    print_bom_mode_choices = ['grouped', 'ungrouped']
    print_layer_view_choices = ['auto', 'F', 'FB', 'B']
    highlight_pin1_choices = ['none', 'all']
    default_show_group_fields = ["Value", "Footprint"]
    default_sort_order = [
        'C', 'R', 'L', 'D', 'U', 'Y', 'X', 'F', 'SW', 'A',
        '~',
        'HS', 'CNN', 'J', 'P', 'NT', 'MH',
    ]
    html_config_fields = [
        'highlight_pin1', 'board_rotation', 'offset_back_rotation',
        'kicad_text_formatting', 'print_bom_mode', 'print_layer_view',
        'component_sort_order',
    ]

    # Render defaults
    highlight_pin1 = highlight_pin1_choices[0]
    board_rotation = 0
    offset_back_rotation = False
    kicad_text_formatting = True

    # Output defaults
    compression = True
    open_browser = True
    print_bom_mode = print_bom_mode_choices[0]
    print_layer_view = print_layer_view_choices[0]
    bom_dest_dir = 'bom'
    bom_name_format = 'print_bom'

    # BOM/filter defaults
    component_sort_order = default_sort_order
    component_blacklist = []
    blacklist_virtual = True
    blacklist_empty_val = False
    include_tracks = False
    include_nets = False

    # Extra fields section
    extra_data_file = None
    netlist_initial_directory = ''
    show_fields = default_show_group_fields
    group_fields = default_show_group_fields
    normalize_field_case = False
    board_variant_field = ''
    board_variant_whitelist = []
    board_variant_blacklist = []
    dnp_field = ''

    # CLI-only field
    kicad_variant = ''

    @staticmethod
    def _split(s):
        """Split comma lists and allow escaped literal commas."""
        return [a.replace('\\,', ',') for a in re.split(r'(?<!\\),', s) if a]

    @staticmethod
    def _join(lst):
        return ','.join([s.replace(',', '\\,') for s in lst])

    def __init__(self, version, local_dir):
        self.version = version
        self.local_config_file = os.path.join(local_dir, 'printbom.config.ini')
        self.global_config_file = os.path.join(
            os.path.dirname(__file__), '..', 'config.ini')

    def _normalize(self):
        if self.print_bom_mode not in self.print_bom_mode_choices:
            self.print_bom_mode = self.print_bom_mode_choices[0]
        if self.print_layer_view not in self.print_layer_view_choices:
            self.print_layer_view = self.print_layer_view_choices[0]
        if self.highlight_pin1 == '0':
            self.highlight_pin1 = 'none'
        if self.highlight_pin1 == '1':
            self.highlight_pin1 = 'all'
        if self.highlight_pin1 not in self.highlight_pin1_choices:
            self.highlight_pin1 = self.highlight_pin1_choices[0]

    def load_from_ini(self):
        """Init from config file if it exists."""
        if os.path.isfile(self.local_config_file):
            file = self.local_config_file
        elif os.path.isfile(self.global_config_file):
            file = self.global_config_file
        else:
            return

        f = get_wx().FileConfig(localFilename=file)

        f.SetPath('/output')
        self.bom_dest_dir = f.Read('bom_dest_dir', self.bom_dest_dir)
        self.bom_name_format = f.Read('bom_name_format', self.bom_name_format)
        self.compression = f.ReadBool('compression', self.compression)
        self.open_browser = f.ReadBool('open_browser', self.open_browser)
        self.print_bom_mode = f.Read('print_bom_mode', self.print_bom_mode)
        self.print_layer_view = f.Read(
            'print_layer_view', self.print_layer_view)

        f.SetPath('/render')
        self.highlight_pin1 = f.Read('highlight_pin1', self.highlight_pin1)
        self.board_rotation = f.ReadInt('board_rotation', self.board_rotation)
        self.offset_back_rotation = f.ReadBool(
            'offset_back_rotation', self.offset_back_rotation)

        f.SetPath('/bom')
        self.component_sort_order = self._split(f.Read(
            'component_sort_order',
            ','.join(self.component_sort_order)))
        self.component_blacklist = self._split(f.Read(
            'component_blacklist',
            ','.join(self.component_blacklist)))
        self.blacklist_virtual = f.ReadBool(
            'blacklist_virtual', self.blacklist_virtual)
        self.blacklist_empty_val = f.ReadBool(
            'blacklist_empty_val', self.blacklist_empty_val)

        f.SetPath('/fields')
        self.show_fields = self._split(f.Read(
            'show_fields', self._join(self.show_fields)))
        self.group_fields = self._split(f.Read(
            'group_fields', self._join(self.group_fields)))
        self.normalize_field_case = f.ReadBool(
            'normalize_field_case', self.normalize_field_case)
        self.board_variant_field = f.Read(
            'board_variant_field', self.board_variant_field)
        self.board_variant_whitelist = self._split(f.Read(
            'board_variant_whitelist',
            self._join(self.board_variant_whitelist)))
        self.board_variant_blacklist = self._split(f.Read(
            'board_variant_blacklist',
            self._join(self.board_variant_blacklist)))
        self.dnp_field = f.Read('dnp_field', self.dnp_field)
        self._normalize()

    def save(self, locally):
        file = self.local_config_file if locally else self.global_config_file
        print('Saving to', file)
        f = get_wx().FileConfig(localFilename=file)

        f.SetPath('/output')
        bom_dest_dir = self.bom_dest_dir
        if bom_dest_dir.startswith(self.netlist_initial_directory):
            bom_dest_dir = os.path.relpath(
                bom_dest_dir, self.netlist_initial_directory)
        f.Write('bom_dest_dir', bom_dest_dir)
        f.Write('bom_name_format', self.bom_name_format)
        f.WriteBool('compression', self.compression)
        f.WriteBool('open_browser', self.open_browser)
        f.Write('print_bom_mode', self.print_bom_mode)
        f.Write('print_layer_view', self.print_layer_view)

        f.SetPath('/render')
        f.Write('highlight_pin1', self.highlight_pin1)
        f.WriteInt('board_rotation', self.board_rotation)
        f.WriteBool('offset_back_rotation', self.offset_back_rotation)

        f.SetPath('/bom')
        f.Write('component_sort_order', ','.join(self.component_sort_order))
        f.Write('component_blacklist', ','.join(self.component_blacklist))
        f.WriteBool('blacklist_virtual', self.blacklist_virtual)
        f.WriteBool('blacklist_empty_val', self.blacklist_empty_val)

        f.SetPath('/fields')
        f.Write('show_fields', self._join(self.show_fields))
        f.Write('group_fields', self._join(self.group_fields))
        f.WriteBool('normalize_field_case', self.normalize_field_case)
        f.Write('board_variant_field', self.board_variant_field)
        f.Write('board_variant_whitelist',
                self._join(self.board_variant_whitelist))
        f.Write('board_variant_blacklist',
                self._join(self.board_variant_blacklist))
        f.Write('dnp_field', self.dnp_field)
        f.Flush()

    def set_from_dialog(self, dlg):
        general = dlg.general
        bom = getattr(dlg, 'bom', dlg.general)

        self.bom_dest_dir = dlg.general.bomDirPicker.Path
        self.bom_name_format = dlg.general.fileNameFormatTextControl.Value
        self.compression = dlg.general.compressionCheckbox.IsChecked()
        self.open_browser = dlg.general.openBrowserCheckbox.IsChecked()
        self.print_bom_mode = self.print_bom_mode_choices[
            dlg.general.printBomMode.Selection]
        self.print_layer_view = self.print_layer_view_choices[
            dlg.general.printLayerView.Selection]

        if hasattr(general, 'highlightPin1Checkbox'):
            self.highlight_pin1 = (
                'all' if general.highlightPin1Checkbox.IsChecked()
                else 'none'
            )
        elif hasattr(general, 'highlightPin1'):
            self.highlight_pin1 = (
                'all' if general.highlightPin1.Selection else 'none'
            )
        self.board_rotation = dlg.general.boardRotationSlider.Value
        self.offset_back_rotation = \
            dlg.general.offsetBackRotationCheckbox.IsChecked()

        self.component_sort_order = bom.componentSortOrderBox.GetItems()
        self.component_blacklist = bom.blacklistBox.GetItems()
        self.blacklist_virtual = bom.blacklistVirtualCheckbox.IsChecked()
        self.blacklist_empty_val = bom.blacklistEmptyValCheckbox.IsChecked()

        self.extra_data_file = dlg.fields.extraDataFilePicker.Path
        self.show_fields = dlg.fields.GetShowFields()
        self.group_fields = dlg.fields.GetGroupFields()
        self.normalize_field_case = dlg.fields.normalizeCaseCheckbox.Value
        self.board_variant_field = ''
        self.board_variant_whitelist = []
        self.board_variant_blacklist = []
        self.dnp_field = ''
        self._normalize()

    def transfer_to_dialog(self, dlg):
        import os.path
        general = dlg.general
        bom = getattr(dlg, 'bom', dlg.general)

        if os.path.isabs(self.bom_dest_dir):
            general.bomDirPicker.Path = self.bom_dest_dir
        else:
            general.bomDirPicker.Path = os.path.join(
                self.netlist_initial_directory, self.bom_dest_dir)
        general.fileNameFormatTextControl.Value = self.bom_name_format
        general.compressionCheckbox.Value = self.compression
        general.openBrowserCheckbox.Value = self.open_browser
        general.printBomMode.Selection = \
            self.print_bom_mode_choices.index(self.print_bom_mode)
        general.printLayerView.Selection = \
            self.print_layer_view_choices.index(self.print_layer_view)

        if hasattr(general, 'highlightPin1Checkbox'):
            general.highlightPin1Checkbox.Value = self.highlight_pin1 == 'all'
        elif hasattr(general, 'highlightPin1'):
            general.highlightPin1.Selection = (
                1 if self.highlight_pin1 == 'all' else 0
            )
        general.boardRotationSlider.Value = self.board_rotation
        general.offsetBackRotationCheckbox.Value = self.offset_back_rotation

        bom.componentSortOrderBox.SetItems(self.component_sort_order)
        bom.blacklistBox.SetItems(self.component_blacklist)
        bom.blacklistVirtualCheckbox.Value = self.blacklist_virtual
        bom.blacklistEmptyValCheckbox.Value = self.blacklist_empty_val

        dlg.fields.extraDataFilePicker.SetInitialDirectory(
            self.netlist_initial_directory)

        dlg.fields.SetCheckedFields(self.show_fields, self.group_fields)
        dlg.fields.normalizeCaseCheckbox.Value = self.normalize_field_case

        if self.kicad_variant != '':
            dlg.fields.variantLabel.Show()
        dlg.fields.variantLabel.SetLabel(
            f'Current variant: {self.kicad_variant}')
        dlg.finish_init()

    @classmethod
    def add_options(cls, parser, version):
        parser.add_argument('--show-dialog', action='store_true',
                            help='Shows config dialog. All flags except '
                                 '--kicad-variant will be ignored.')
        parser.add_argument('--kicad-variant', default='',
                            help='KiCad board variant, empty is default '
                                 'variant. (Only for KiCad v10+)')
        parser.add_argument('--version', action='version', version=version)

        parser.add_argument('--print-mode',
                            default=cls.print_bom_mode,
                            choices=cls.print_bom_mode_choices,
                            help='Printable output grouping mode.')
        parser.add_argument('--print-layer-view', '--print-sides',
                            default=cls.print_layer_view,
                            choices=cls.print_layer_view_choices,
                            help='Board side(s) shown in printable output.')
        parser.add_argument('--highlight-pin1',
                            default=cls.highlight_pin1_choices[0],
                            const=cls.highlight_pin1_choices[1],
                            choices=cls.highlight_pin1_choices,
                            nargs='?',
                            help='Highlight first pin.')
        parser.add_argument('--board-rotation', type=int,
                            default=cls.board_rotation * 5,
                            help='Board rotation in degrees (-180 to 180). '
                                 'Will be rounded to multiple of 5.')
        parser.add_argument('--offset-back-rotation',
                            help='Offset the back of the pcb by 180 degrees.',
                            action='store_true')
        parser.add_argument('--no-compression',
                            help='Disable compression of pcb data.',
                            action='store_true')
        parser.add_argument('--no-browser', help='Do not launch browser.',
                            action='store_true')

        parser.add_argument('--dest-dir', default=cls.bom_dest_dir,
                            help='Destination directory for BOM file '
                                 'relative to pcb file directory.')
        parser.add_argument('--name-format', default=cls.bom_name_format,
                            help=cls.FILE_NAME_FORMAT_HINT.replace('%', '%%'))
        parser.add_argument('--sort-order',
                            help='Default sort order for components. '
                                 'Must contain "~" once.',
                            default=','.join(cls.component_sort_order))
        parser.add_argument('--blacklist',
                            default=','.join(cls.component_blacklist),
                            help='List of comma separated blacklisted '
                                 'components or prefixes with *. '
                                 'E.g. "X1,MH*"')
        parser.add_argument('--no-blacklist-virtual', action='store_true',
                            help='Do not blacklist virtual components.')
        parser.add_argument('--blacklist-empty-val', action='store_true',
                            help='Blacklist components with empty value.')

        parser.add_argument('--netlist-file',
                            help='(Deprecated) Path to netlist or xml file.')
        parser.add_argument('--extra-data-file',
                            help='Path to netlist or xml file.')
        parser.add_argument('--extra-fields',
                            help='Passing --extra-fields "X,Y" is a shortcut '
                                 'for --show-fields and --group-fields '
                                 'with values "Value,Footprint,X,Y"')
        parser.add_argument('--show-fields',
                            default=cls._join(cls.show_fields),
                            help='List of fields to show in the BOM.')
        parser.add_argument('--group-fields',
                            default=cls._join(cls.group_fields),
                            help='Fields that components will be grouped by.')
        parser.add_argument('--normalize-field-case',
                            help='Normalize extra field name case. E.g. "MPN" '
                                 ', "mpn" will be considered the same field.',
                            action='store_true')
        parser.add_argument('--variant-field',
                            help='Name of the extra field that stores board '
                                 'variant for component.')
        parser.add_argument('--variants-whitelist', default='',
                            help='List of board variants to include in the '
                                 'BOM. Use "<empty>" to denote not set or '
                                 'empty value.')
        parser.add_argument('--variants-blacklist', default='',
                            help='List of board variants to exclude from the '
                                 'BOM. Use "<empty>" to denote not set or '
                                 'empty value.')
        parser.add_argument('--dnp-field', default=cls.dnp_field,
                            help='Name of the extra field that indicates do '
                                 'not populate status. Components with this '
                                 'field not empty will be excluded.')

    def set_from_args(self, args):
        import math

        self.kicad_variant = args.kicad_variant
        self.print_bom_mode = args.print_mode
        self.print_layer_view = args.print_layer_view
        self.highlight_pin1 = args.highlight_pin1
        self.board_rotation = math.fmod(args.board_rotation // 5, 37)
        self.offset_back_rotation = args.offset_back_rotation
        self.compression = not args.no_compression
        self.open_browser = not args.no_browser

        self.bom_dest_dir = args.dest_dir
        self.bom_name_format = args.name_format
        self.component_sort_order = self._split(args.sort_order)
        self.component_blacklist = self._split(args.blacklist)
        self.blacklist_virtual = not args.no_blacklist_virtual
        self.blacklist_empty_val = args.blacklist_empty_val

        self.extra_data_file = args.extra_data_file or args.netlist_file
        if args.extra_fields is not None:
            self.show_fields = self.default_show_group_fields + \
                self._split(args.extra_fields)
            self.group_fields = self.show_fields
        else:
            self.show_fields = self._split(args.show_fields)
            self.group_fields = self._split(args.group_fields)
        self.normalize_field_case = args.normalize_field_case
        self.board_variant_field = args.variant_field
        self.board_variant_whitelist = self._split(args.variants_whitelist)
        self.board_variant_blacklist = self._split(args.variants_blacklist)
        self.dnp_field = args.dnp_field
        self._normalize()

    def get_html_config(self):
        d = {f: getattr(self, f) for f in self.html_config_fields}
        d["fields"] = self.show_fields
        return json.dumps(d)
