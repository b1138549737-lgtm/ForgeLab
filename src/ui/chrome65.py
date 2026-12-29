"""ForgeLab window chrome. Keep browser content outside the native command bar."""
from pathlib import Path


def attach(window, owner=None):
    import System
    from System.Windows import Forms as F
    from System.Drawing import Color, Font, Size, Point, FontStyle
    import ctypes as c

    form = window.native
    if not form or F.SystemInformation.HighContrast or getattr(window, '_chrome65', None):
        return
    user = c.windll.user32
    hwnd = c.c_void_p(form.Handle.ToInt64())
    scale = form.DeviceDpi / 96
    px = lambda n: int(n * scale + .5)
    color = lambda code: Color.FromArgb(*bytes.fromhex(code))
    bg = color('f6f8fe')
    ink = color('273454')
    accent = color('3854ed')
    hover = color('e5ebfc')
    bar = F.Panel()
    bar.Dock = F.DockStyle.Top
    bar.Height = px(44)
    bar.BackColor = bg
    tip = F.ToolTip()
    font = Font('Microsoft YaHei UI', 10)
    bold = Font('Segoe UI', 12, FontStyle.Bold)
    glyph = Font('Segoe MDL2 Assets', 10)
    nodes = {}
    portal = owner is not None

    def label(key, text, width, hint='', icon=False):
        node = F.Button() if hint else F.Label()
        node.Name = key
        node.AutoSize = False
        node.Font = glyph if icon else font
        node.Text = text
        node.Width = px(width)
        node.Height = px(34)
        node.Top = px(5)
        node.BackColor = bg
        node.ForeColor = ink
        node.AutoEllipsis = True
        node.AccessibleName = hint or text
        node.UseMnemonic = False
        if hint:
            node.FlatStyle = F.FlatStyle.Flat
            node.FlatAppearance.BorderSize = 0
            node.FlatAppearance.MouseOverBackColor = hover
            node.FlatAppearance.MouseDownBackColor = color('d3defb')
            tip.SetToolTip(node, hint)
        nodes[key] = node
        bar.Controls.Add(node)
        return node

    logo = F.PictureBox()
    logo.SizeMode = F.PictureBoxSizeMode.Zoom
    asset = Path(__file__).with_name('ForgeLab.ico')
    from System.Drawing import Bitmap
    import io
    from PIL import Image
    buffer = io.BytesIO()
    with Image.open(asset) as icon:
        icon.thumbnail((px(46),px(46)))
        icon.save(buffer, 'PNG')
    stream = System.IO.MemoryStream(System.Array[System.Byte](buffer.getvalue()))
    logo.Image = Bitmap(Bitmap(stream), Size(px(23), px(23)))
    stream.Dispose()
    logo.Size = Size(px(23), px(23))
    logo.Location = Point(px(13), px(8))
    bar.Controls.Add(logo)
    brand = label('brand', 'ForgeLab', 82, '返回工作台')
    brand.Font = bold
    brand.Left = px(39)
    divider = F.Panel()
    divider.Location = Point(px(127), px(11))
    divider.Size = Size(1, px(18))
    divider.BackColor = color('d3dcef')
    bar.Controls.Add(divider)
    edge = F.Panel()
    edge.Dock = F.DockStyle.Bottom
    edge.Height = 1
    edge.BackColor = color('dfe5f4')
    bar.Controls.Add(edge)
    project = label('project', '立创开源硬件 · 原页' if portal else '我的项目  ⌄',
                    168, '返回工作台' if portal else '切换项目')
    project.Left = px(136)
    project.ForeColor = accent
    project.BackColor = color('e9eeff')
    stage = label('stage', '作者资料' if portal else '本地工作区', 148, '查看资料来源' if portal else '查看复刻进度')
    stage.Left = px(309)
    more = label('more', '刷新原页' if portal else '新建复刻', 83, '重新加载' if portal else '新建复刻或询问助手')
    more.ForeColor = accent
    settings = label('settings', '\ue713' if not portal else '\ue72b', 36,
                     '偏好设置' if not portal else '返回工作台', True)
    minimize = label('min', '\ue921', 46, '最小化', True)
    maximize = label('max', '\ue922', 46, '最大化或还原', True)
    close = label('close', '\ue8bb', 46, '关闭', True)
    close.FlatAppearance.MouseOverBackColor = color('d72b40')
    close.MouseEnter += lambda *_: setattr(close, 'ForeColor', Color.White)
    close.MouseLeave += lambda *_: setattr(close, 'ForeColor', ink)
    for n in (minimize, maximize, close):
        n.Top = 0
        n.Height = bar.Height - 1

    def layout(*_):
        x = bar.ClientSize.Width
        for n in (close, maximize, minimize, settings, more):
            x -= n.Width
            n.Left = x
        room=x-project.Left-px(18)
        stage.Visible=room>=px(320)
        stage.Width=px(177)
        project.Width=max(px(95),min(px(600),room-(px(187) if room>=px(320) else 0)))
        stage.Left=project.Right+px(8)
        project.Visible=room>=px(95)
        maximize.Text = '\ue923' if form.WindowState == F.FormWindowState.Maximized else '\ue922'

    restore_bounds = None

    def dispatch(sender, _):
        nonlocal restore_bounds
        key = sender.Name
        if key == 'min':
            form.WindowState = F.FormWindowState.Minimized
        elif key == 'max':
            if form.WindowState == F.FormWindowState.Maximized:
                form.WindowState = F.FormWindowState.Normal
                if restore_bounds is not None:
                    form.Bounds = restore_bounds
                    restore_bounds = None
            else:
                restore_bounds = form.Bounds
                screen=F.Screen.FromHandle(form.Handle)
                area=screen.WorkingArea
                from System.Drawing import Rectangle
                form.MaximizedBounds=Rectangle(area.Left-screen.Bounds.Left,area.Top-screen.Bounds.Top,area.Width,area.Height)
                form.WindowState = F.FormWindowState.Maximized
        elif key == 'close':
            form.Close()
        elif portal:
            if key == 'more':
                form.webview.Reload()
            elif key == 'stage':
                if form.webview.Source is not None:
                    tip.Show(str(form.webview.Source.GetLeftPart(System.UriPartial.Authority)), stage, 2400)
            elif owner.native and not owner.native.IsDisposed:
                if owner.native.WindowState == F.FormWindowState.Minimized:
                    owner.native.WindowState = F.FormWindowState.Normal
                owner.native.Activate()
        elif form.webview.CoreWebView2:
            # Only the local application window gets a bridge. Never forward web content.
            form.webview.CoreWebView2.ExecuteScriptAsync(
                "window.studio64?.command65('" + key + "')")

    def move(_, event):
        if event.Button == F.MouseButtons.Left:
            if event.Clicks == 2:
                maximize.PerformClick()
            else:
                user.ReleaseCapture()
                user.PostMessageW(hwnd, 0x00A1, 2, user.GetMessagePos())

    for n in nodes.values():
        n.Click += dispatch
    bar.MouseDown += move
    logo.MouseDown += move
    bar.Resize += layout
    form.Resize += layout
    form.FormClosed += lambda *_: (tip.Dispose(), logo.Image.Dispose())
    form.Controls.Add(bar)
    bar.SendToBack()
    layout()
    # Remove only the native caption. Keep the sizing border and system menu.
    old = user.GetWindowLongW(hwnd, -16)
    user.SetWindowLongW(hwnd, -16, old & ~0x00c00000)
    user.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x37)
    window._chrome65 = (bar, nodes, tip)

    def appearance(dark, palette):
        def apply():
            nonlocal ink
            if bar.IsDisposed:return
            ink=color('dbe6fc' if dark else '273454')
            fill=color('101a2c' if dark else 'f6f8fe')
            accent=color({'blue':('3854ed','acc1ff'),'jade':('007962','72dec9'),
                          'violet':('7134cc','d2b2ff')}[palette][int(dark)])
            bar.BackColor=fill
            divider.BackColor=edge.BackColor=color('344059' if dark else 'dfe5f4')
            for key,node in nodes.items():
                node.BackColor=fill
                node.ForeColor=accent if key in ('project','more') else ink
                if key!='close':
                    node.FlatAppearance.MouseOverBackColor=color('29374f' if dark else 'e5ebfc')
                    node.FlatAppearance.MouseDownBackColor=color('314666' if dark else 'd3defb')
            project.BackColor=color('21304b' if dark else 'e9eeff')
        form.BeginInvoke(System.Action(apply))
    window._appearance66=appearance


def update(window, title, step):
    if not getattr(window, '_chrome65', None):
        return
    import System
    def apply():
        _, nodes, tip = window._chrome65
        active = 0 <= step < 7
        names = ('了解项目', '工程核对', 'PCB 打样', '元件采购', '焊接装配', '固件烧录', '通电验收')
        nodes['project'].Text = (title if active else '我的项目') + '  ⌄'
        tip.SetToolTip(nodes['project'], title if active else '切换项目')
        nodes['stage'].Text = f'0{step + 1} / 07    {names[step]}' if active else '本地工作区'
        nodes['more'].Text = '✦  助手' if active else '＋ 新建复刻'
    window.native.BeginInvoke(System.Action(apply))
