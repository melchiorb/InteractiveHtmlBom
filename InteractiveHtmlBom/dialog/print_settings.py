"""Printable output controls for the settings dialog."""


def add_print_settings(panel, wx):
    print_sizer = wx.StaticBoxSizer(
        wx.StaticBox(panel, wx.ID_ANY, "Printable assembly sheets"),
        wx.VERTICAL)
    panel.generatePrintCheckbox = wx.CheckBox(
        print_sizer.GetStaticBox(), wx.ID_ANY,
        "Generate printable assembly sheets")
    print_sizer.Add(panel.generatePrintCheckbox, 0, wx.ALL, 5)
    panel.GetSizer().Add(print_sizer, 0, wx.ALL | wx.EXPAND, 5)
