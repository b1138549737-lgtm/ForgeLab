"""Use the native window controls and follow the light workspace palette."""
def style(win, owner=None, custom=True):
    def apply():
        import System
        def update():
            import ctypes as c
            form = win.native
            form.ShowIcon = False
            if custom:
                from src.ui.chrome65 import attach
                try:
                    attach(win, owner)
                except Exception as exc:
                    win._chrome_error = str(exc)
            from System.Windows.Forms import SystemInformation
            if SystemInformation.HighContrast:
                return
            for attr, color in ((35, 0xfcf9f7), (36, 0x402b20)):
                value = c.c_uint(color)
                c.windll.dwmapi.DwmSetWindowAttribute(
                    c.c_void_p(form.Handle.ToInt64()), attr, c.byref(value), 4)
        try:
            win.native.Invoke(System.Action(update))
        except Exception:
            # Unsupported native chrome must never block the workspace.
            return
    win.events.before_show += apply
    if win.native is not None:
        apply()
