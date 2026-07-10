# -*- coding: utf-8 -*-

import wx
import wx.grid
import wx.xrc


class SettingsDialogBase(wx.Dialog):

    def __init__(self, parent):
        wx.Dialog.__init__(
            self, parent, id=wx.ID_ANY, title=u"PrintBOM",
            pos=wx.DefaultPosition, size=wx.Size(560, 680),
            style=wx.DEFAULT_DIALOG_STYLE | wx.STAY_ON_TOP |
            wx.RESIZE_BORDER | wx.BORDER_DEFAULT)
        self.SetSizeHints(wx.DefaultSize, wx.DefaultSize)
        self.Centre(wx.BOTH)


class SettingsDialogPanel(wx.Panel):

    def __init__(self, parent, id=wx.ID_ANY, pos=wx.DefaultPosition,
                 size=wx.Size(400, 300), style=wx.TAB_TRAVERSAL,
                 name=wx.EmptyString):
        wx.Panel.__init__(
            self, parent, id=id, pos=pos, size=size, style=style, name=name)

        root_sizer = wx.BoxSizer(wx.VERTICAL)
        self.notebook = wx.Notebook(
            self, wx.ID_ANY, wx.DefaultPosition, wx.DefaultSize,
            wx.NB_TOP | wx.BORDER_DEFAULT)
        root_sizer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 5)

        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.saveSettingsBtn = wx.Button(
            self, wx.ID_ANY, u"Save current settings...",
            wx.DefaultPosition, wx.DefaultSize, 0 | wx.BORDER_DEFAULT)
        button_sizer.Add(self.saveSettingsBtn, 0, wx.ALL, 5)
        button_sizer.Add((50, 0), 1, wx.EXPAND, 5)

        self.generateBomBtn = wx.Button(
            self, wx.ID_ANY, u"Generate PrintBOM",
            wx.DefaultPosition, wx.DefaultSize, 0 | wx.BORDER_DEFAULT)
        self.generateBomBtn.SetDefault()
        button_sizer.Add(self.generateBomBtn, 0, wx.ALL, 5)

        self.cancelBtn = wx.Button(
            self, wx.ID_CANCEL, u"Cancel",
            wx.DefaultPosition, wx.DefaultSize, 0 | wx.BORDER_DEFAULT)
        button_sizer.Add(self.cancelBtn, 0, wx.ALL, 5)
        root_sizer.Add(button_sizer, 0, wx.EXPAND, 5)

        self.SetSizer(root_sizer)
        self.Layout()

        self.saveSettingsBtn.Bind(wx.EVT_BUTTON, self.OnSave)
        self.generateBomBtn.Bind(wx.EVT_BUTTON, self.OnGenerateBom)
        self.cancelBtn.Bind(wx.EVT_BUTTON, self.OnExit)

    def OnSave(self, event):
        event.Skip()

    def OnGenerateBom(self, event):
        event.Skip()

    def OnExit(self, event):
        event.Skip()


class GeneralSettingsPanelBase(wx.Panel):

    def __init__(self, parent, id=wx.ID_ANY, pos=wx.DefaultPosition,
                 size=wx.Size(-1, -1), style=wx.TAB_TRAVERSAL,
                 name=wx.EmptyString):
        wx.Panel.__init__(
            self, parent, id=id, pos=pos, size=size, style=style, name=name)

        root_sizer = wx.BoxSizer(wx.VERTICAL)

        output_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Output"), wx.VERTICAL)
        output_grid = wx.FlexGridSizer(0, 2, 0, 0)
        output_grid.AddGrowableCol(1)
        output_grid.SetFlexibleDirection(wx.BOTH)
        output_grid.SetNonFlexibleGrowMode(wx.FLEX_GROWMODE_SPECIFIED)

        self.m_staticText8 = wx.StaticText(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"Directory",
            wx.DefaultPosition, wx.DefaultSize, 0)
        output_grid.Add(
            self.m_staticText8, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)

        self.bomDirPicker = wx.DirPickerCtrl(
            output_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            u"Select BOM folder", wx.DefaultPosition, wx.DefaultSize,
            wx.DIRP_SMALL | wx.DIRP_USE_TEXTCTRL | wx.BORDER_SIMPLE)
        output_grid.Add(
            self.bomDirPicker, 1,
            wx.ALIGN_CENTER_VERTICAL | wx.ALL | wx.EXPAND, 5)

        self.m_staticText9 = wx.StaticText(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"Name format",
            wx.DefaultPosition, wx.DefaultSize, 0)
        output_grid.Add(
            self.m_staticText9, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)

        name_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.fileNameFormatTextControl = wx.TextCtrl(
            output_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, 0)
        name_sizer.Add(
            self.fileNameFormatTextControl, 1,
            wx.ALIGN_CENTER_VERTICAL | wx.BOTTOM | wx.LEFT | wx.TOP, 5)
        self.m_btnNameHint = wx.Button(
            output_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnNameHint.SetMinSize(wx.Size(30, 30))
        name_sizer.Add(
            self.m_btnNameHint, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        output_grid.Add(name_sizer, 1, wx.EXPAND, 5)

        mode_label = wx.StaticText(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"BOM rows",
            wx.DefaultPosition, wx.DefaultSize, 0)
        output_grid.Add(mode_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.printBomMode = wx.Choice(
            output_sizer.GetStaticBox(), wx.ID_ANY,
            wx.DefaultPosition, wx.DefaultSize, [u"Grouped", u"Ungrouped"],
            0)
        output_grid.Add(self.printBomMode, 0, wx.ALL | wx.EXPAND, 5)

        layer_label = wx.StaticText(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"PCB side",
            wx.DefaultPosition, wx.DefaultSize, 0)
        output_grid.Add(layer_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.printLayerView = wx.Choice(
            output_sizer.GetStaticBox(), wx.ID_ANY,
            wx.DefaultPosition, wx.DefaultSize,
            [u"Component side", u"Front", u"Front and Back", u"Back"], 0)
        output_grid.Add(self.printLayerView, 0, wx.ALL | wx.EXPAND, 5)

        output_options = wx.BoxSizer(wx.HORIZONTAL)
        self.compressionCheckbox = wx.CheckBox(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"Compression",
            wx.DefaultPosition, wx.DefaultSize, 0)
        self.compressionCheckbox.SetValue(True)
        output_options.Add(self.compressionCheckbox, 0, wx.ALL, 5)
        self.openBrowserCheckbox = wx.CheckBox(
            output_sizer.GetStaticBox(), wx.ID_ANY, u"Open browser",
            wx.DefaultPosition, wx.DefaultSize, 0)
        self.openBrowserCheckbox.SetValue(True)
        output_options.Add(self.openBrowserCheckbox, 0, wx.ALL, 5)
        output_grid.Add((1, 1), 0, wx.ALL, 5)
        output_grid.Add(output_options, 0, wx.EXPAND, 5)

        output_sizer.Add(output_grid, 0, wx.EXPAND, 5)
        root_sizer.Add(output_sizer, 0, wx.ALL | wx.EXPAND, 5)

        board_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Board"), wx.VERTICAL)
        board_grid = wx.FlexGridSizer(0, 2, 0, 0)
        board_grid.AddGrowableCol(1)

        self.highlightPin1Checkbox = wx.CheckBox(
            board_sizer.GetStaticBox(), wx.ID_ANY, u"Highlight first pin",
            wx.DefaultPosition, wx.DefaultSize, 0)
        board_grid.Add((1, 1), 0, wx.ALL, 5)
        board_grid.Add(self.highlightPin1Checkbox, 0, wx.ALL, 5)

        rotation_label = wx.StaticText(
            board_sizer.GetStaticBox(), wx.ID_ANY, u"Rotation",
            wx.DefaultPosition, wx.DefaultSize, 0)
        board_grid.Add(rotation_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)

        rotation_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.boardRotationSlider = wx.Slider(
            board_sizer.GetStaticBox(), wx.ID_ANY, 0, -36, 36,
            wx.DefaultPosition, wx.DefaultSize, wx.SL_HORIZONTAL)
        rotation_sizer.Add(
            self.boardRotationSlider, 1, wx.ALL | wx.EXPAND, 5)
        self.rotationDegreeLabel = wx.StaticText(
            board_sizer.GetStaticBox(), wx.ID_ANY, u"0 deg",
            wx.DefaultPosition, wx.Size(55, -1),
            wx.ALIGN_RIGHT | wx.ST_NO_AUTORESIZE)
        rotation_sizer.Add(self.rotationDegreeLabel, 0, wx.ALL, 5)
        board_grid.Add(rotation_sizer, 1, wx.EXPAND, 5)

        self.offsetBackRotationCheckbox = wx.CheckBox(
            board_sizer.GetStaticBox(), wx.ID_ANY, u"Offset back rotation",
            wx.DefaultPosition, wx.DefaultSize, 0)
        board_grid.Add((1, 1), 0, wx.ALL, 5)
        board_grid.Add(self.offsetBackRotationCheckbox, 0, wx.ALL, 5)

        board_sizer.Add(board_grid, 0, wx.EXPAND, 5)
        root_sizer.Add(board_sizer, 0, wx.ALL | wx.EXPAND, 5)

        self.SetSizer(root_sizer)
        self.Layout()
        root_sizer.Fit(self)

        self.Bind(wx.EVT_SIZE, self.OnSize)
        self.m_btnNameHint.Bind(wx.EVT_BUTTON, self.OnNameFormatHintClick)
        self.boardRotationSlider.Bind(
            wx.EVT_SLIDER, self.OnBoardRotationSlider)

    def OnSize(self, event):
        event.Skip()

    def OnNameFormatHintClick(self, event):
        event.Skip()

    def OnBoardRotationSlider(self, event):
        event.Skip()


class BomSettingsPanelBase(wx.Panel):

    def __init__(self, parent, id=wx.ID_ANY, pos=wx.DefaultPosition,
                 size=wx.Size(-1, -1), style=wx.TAB_TRAVERSAL,
                 name=wx.EmptyString):
        wx.Panel.__init__(
            self, parent, id=id, pos=pos, size=size, style=style, name=name)

        root_sizer = wx.BoxSizer(wx.VERTICAL)

        sorting_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Component sort order"),
            wx.VERTICAL)
        sort_row = wx.BoxSizer(wx.HORIZONTAL)
        componentSortOrderBoxChoices = []
        self.componentSortOrderBox = wx.ListBox(
            sorting_sizer.GetStaticBox(), wx.ID_ANY, wx.DefaultPosition,
            wx.Size(-1, 120), componentSortOrderBoxChoices,
            wx.LB_SINGLE | wx.BORDER_SIMPLE)
        sort_row.Add(self.componentSortOrderBox, 1, wx.ALL | wx.EXPAND, 5)

        sort_buttons = wx.BoxSizer(wx.VERTICAL)
        self.m_btnSortUp = wx.Button(
            sorting_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnSortUp.SetMinSize(wx.Size(30, 30))
        sort_buttons.Add(self.m_btnSortUp, 0, wx.ALL, 5)
        self.m_btnSortDown = wx.Button(
            sorting_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnSortDown.SetMinSize(wx.Size(30, 30))
        sort_buttons.Add(self.m_btnSortDown, 0, wx.ALL, 5)
        self.m_btnSortAdd = wx.Button(
            sorting_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnSortAdd.SetMinSize(wx.Size(30, 30))
        sort_buttons.Add(self.m_btnSortAdd, 0, wx.ALL, 5)
        self.m_btnSortRemove = wx.Button(
            sorting_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnSortRemove.SetMinSize(wx.Size(30, 30))
        sort_buttons.Add(self.m_btnSortRemove, 0, wx.ALL, 5)
        sort_row.Add(sort_buttons, 0, 0, 5)
        sorting_sizer.Add(sort_row, 1, wx.EXPAND, 5)
        root_sizer.Add(sorting_sizer, 1, wx.ALL | wx.EXPAND, 5)

        blacklist_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Component blacklist"),
            wx.VERTICAL)
        blacklist_row = wx.BoxSizer(wx.HORIZONTAL)
        blacklistBoxChoices = []
        self.blacklistBox = wx.ListBox(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY, wx.DefaultPosition,
            wx.Size(-1, 120), blacklistBoxChoices,
            wx.LB_SINGLE | wx.LB_SORT | wx.BORDER_SIMPLE)
        blacklist_row.Add(self.blacklistBox, 1, wx.ALL | wx.EXPAND, 5)
        blacklist_buttons = wx.BoxSizer(wx.VERTICAL)
        self.m_btnBlacklistAdd = wx.Button(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnBlacklistAdd.SetMinSize(wx.Size(30, 30))
        blacklist_buttons.Add(self.m_btnBlacklistAdd, 0, wx.ALL, 5)
        self.m_btnBlacklistRemove = wx.Button(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnBlacklistRemove.SetMinSize(wx.Size(30, 30))
        blacklist_buttons.Add(self.m_btnBlacklistRemove, 0, wx.ALL, 5)
        blacklist_row.Add(blacklist_buttons, 0, 0, 5)
        blacklist_sizer.Add(blacklist_row, 1, wx.EXPAND, 5)
        self.m_staticText1 = wx.StaticText(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY,
            u"Globs are supported, e.g. MH*",
            wx.DefaultPosition, wx.DefaultSize, 0)
        blacklist_sizer.Add(self.m_staticText1, 0, wx.ALL, 5)
        self.blacklistVirtualCheckbox = wx.CheckBox(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY,
            u"Blacklist virtual components", wx.DefaultPosition,
            wx.DefaultSize, 0)
        self.blacklistVirtualCheckbox.SetValue(True)
        blacklist_sizer.Add(self.blacklistVirtualCheckbox, 0, wx.ALL, 5)
        self.blacklistEmptyValCheckbox = wx.CheckBox(
            blacklist_sizer.GetStaticBox(), wx.ID_ANY,
            u"Blacklist components with empty value",
            wx.DefaultPosition, wx.DefaultSize, 0)
        blacklist_sizer.Add(self.blacklistEmptyValCheckbox, 0, wx.ALL, 5)
        root_sizer.Add(blacklist_sizer, 1, wx.ALL | wx.EXPAND, 5)

        self.SetSizer(root_sizer)
        self.Layout()
        root_sizer.Fit(self)

        self.Bind(wx.EVT_SIZE, self.OnSize)
        self.m_btnSortUp.Bind(wx.EVT_BUTTON, self.OnComponentSortOrderUp)
        self.m_btnSortDown.Bind(wx.EVT_BUTTON, self.OnComponentSortOrderDown)
        self.m_btnSortAdd.Bind(wx.EVT_BUTTON, self.OnComponentSortOrderAdd)
        self.m_btnSortRemove.Bind(wx.EVT_BUTTON, self.OnComponentSortOrderRemove)
        self.m_btnBlacklistAdd.Bind(
            wx.EVT_BUTTON, self.OnComponentBlacklistAdd)
        self.m_btnBlacklistRemove.Bind(
            wx.EVT_BUTTON, self.OnComponentBlacklistRemove)

    def OnSize(self, event):
        event.Skip()

    def OnComponentSortOrderUp(self, event):
        event.Skip()

    def OnComponentSortOrderDown(self, event):
        event.Skip()

    def OnComponentSortOrderAdd(self, event):
        event.Skip()

    def OnComponentSortOrderRemove(self, event):
        event.Skip()

    def OnComponentBlacklistAdd(self, event):
        event.Skip()

    def OnComponentBlacklistRemove(self, event):
        event.Skip()


class FieldsPanelBase(wx.Panel):

    def __init__(self, parent, id=wx.ID_ANY, pos=wx.DefaultPosition,
                 size=wx.Size(-1, -1), style=wx.TAB_TRAVERSAL,
                 name=wx.EmptyString):
        wx.Panel.__init__(
            self, parent, id=id, pos=pos, size=size, style=style, name=name)

        root_sizer = wx.BoxSizer(wx.VERTICAL)

        extra_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Extra data file"), wx.VERTICAL)
        self.extraDataFilePicker = wx.FilePickerCtrl(
            extra_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            u"Select a file", u"Netlist and xml files (*.net; *.xml)|*.net;*.xml",
            wx.DefaultPosition, wx.DefaultSize,
            wx.FLP_DEFAULT_STYLE | wx.FLP_FILE_MUST_EXIST | wx.FLP_OPEN |
            wx.FLP_SMALL | wx.FLP_USE_TEXTCTRL | wx.BORDER_SIMPLE)
        extra_sizer.Add(
            self.extraDataFilePicker, 0,
            wx.EXPAND | wx.BOTTOM | wx.RIGHT | wx.LEFT, 5)
        self.variantLabel = wx.StaticText(
            extra_sizer.GetStaticBox(), wx.ID_ANY, u"Current variant:",
            wx.DefaultPosition, wx.DefaultSize, 0)
        self.variantLabel.Hide()
        extra_sizer.Add(self.variantLabel, 0, wx.ALL, 5)
        root_sizer.Add(extra_sizer, 0, wx.ALL | wx.EXPAND, 5)

        fields_sizer = wx.StaticBoxSizer(
            wx.StaticBox(self, wx.ID_ANY, u"Fields"), wx.VERTICAL)
        fields_row = wx.BoxSizer(wx.HORIZONTAL)
        self.fieldsGrid = wx.grid.Grid(
            fields_sizer.GetStaticBox(), wx.ID_ANY,
            wx.DefaultPosition, wx.DefaultSize, 0)
        self.fieldsGrid.CreateGrid(2, 3)
        self.fieldsGrid.EnableEditing(True)
        self.fieldsGrid.EnableGridLines(True)
        self.fieldsGrid.EnableDragGridSize(False)
        self.fieldsGrid.SetMargins(0, 0)
        self.fieldsGrid.AutoSizeColumns()
        self.fieldsGrid.EnableDragColMove(False)
        self.fieldsGrid.EnableDragColSize(True)
        self.fieldsGrid.SetColLabelValue(0, u"Show")
        self.fieldsGrid.SetColLabelValue(1, u"Group")
        self.fieldsGrid.SetColLabelValue(2, u"Name")
        self.fieldsGrid.SetColLabelSize(30)
        self.fieldsGrid.SetColLabelAlignment(wx.ALIGN_CENTER, wx.ALIGN_CENTER)
        self.fieldsGrid.EnableDragRowSize(False)
        self.fieldsGrid.SetRowLabelSize(0)
        self.fieldsGrid.SetRowLabelAlignment(wx.ALIGN_CENTER, wx.ALIGN_CENTER)
        self.fieldsGrid.SetDefaultCellAlignment(wx.ALIGN_CENTER, wx.ALIGN_TOP)
        self.fieldsGrid.SetMaxSize(wx.Size(-1, 200))
        fields_row.Add(self.fieldsGrid, 1, wx.ALL | wx.EXPAND, 5)

        field_buttons = wx.BoxSizer(wx.VERTICAL)
        self.m_btnUp = wx.Button(
            fields_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnUp.SetMinSize(wx.Size(30, 30))
        field_buttons.Add(self.m_btnUp, 0, wx.ALL, 5)
        self.m_btnDown = wx.Button(
            fields_sizer.GetStaticBox(), wx.ID_ANY, wx.EmptyString,
            wx.DefaultPosition, wx.DefaultSize, wx.BU_EXACTFIT)
        self.m_btnDown.SetMinSize(wx.Size(30, 30))
        field_buttons.Add(self.m_btnDown, 0, wx.ALL, 5)
        fields_row.Add(field_buttons, 0, 0, 5)
        fields_sizer.Add(fields_row, 1, wx.EXPAND, 5)

        self.normalizeCaseCheckbox = wx.CheckBox(
            fields_sizer.GetStaticBox(), wx.ID_ANY,
            u"Normalize field name case", wx.DefaultPosition,
            wx.DefaultSize, 0)
        fields_sizer.Add(
            self.normalizeCaseCheckbox, 0, wx.ALL | wx.EXPAND, 5)
        root_sizer.Add(fields_sizer, 1, wx.ALL | wx.EXPAND, 5)

        self.SetSizer(root_sizer)
        self.Layout()
        root_sizer.Fit(self)

        self.Bind(wx.EVT_SIZE, self.OnSize)
        self.extraDataFilePicker.Bind(
            wx.EVT_FILEPICKER_CHANGED, self.OnExtraDataFileChanged)
        self.fieldsGrid.Bind(
            wx.grid.EVT_GRID_CELL_LEFT_CLICK, self.OnGridCellClicked)
        self.m_btnUp.Bind(wx.EVT_BUTTON, self.OnFieldsUp)
        self.m_btnDown.Bind(wx.EVT_BUTTON, self.OnFieldsDown)
        self.normalizeCaseCheckbox.Bind(
            wx.EVT_CHECKBOX, self.OnExtraDataFileChanged)

    def OnSize(self, event):
        event.Skip()

    def OnExtraDataFileChanged(self, event):
        event.Skip()

    def OnGridCellClicked(self, event):
        event.Skip()

    def OnFieldsUp(self, event):
        event.Skip()

    def OnFieldsDown(self, event):
        event.Skip()
