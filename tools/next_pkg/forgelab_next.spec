from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

here = Path(SPECPATH)
root = here.parents[1]
icon = "tools/studio64/ForgeLab.ico"
datas = [(str(root / file), str(Path(file).parent)) for file in (
    "VERSION", "PREVIEW", "LICENSE", "THIRD_PARTY_NOTICES.md", "ACCEPTANCE.md",
    "examples/eda/interface.json", icon)]
datas.append((str(root / "frontend/dist"), "frontend/dist"))
binaries = []
for module in ("pythonnet", "clr_loader"):
    datas.extend(collect_data_files(module))
    binaries.extend(collect_dynamic_libs(module))

a = Analysis([str(here / name) for name in ("gui_entry.py", "mcp_entry.py")],
    pathex=[str(root)], datas=datas, binaries=binaries,
    hiddenimports=["webview.platforms.edgechromium", "webview.platforms.winforms",
                   "clr", "pythonnet", "clr_loader", "PIL.Image", "src.api",
                   "src.mcp_server", "src.check", "src.eda", "src.intake", "src.web_intake",
                   "src.providers", "src.help", "src.agent_lab.esp_station",
                   "src.ui.project_space", "src.environment"],
    excludes=["playwright", "matplotlib", "pandas", "scipy", "numpy", "pytest",
              "IPython", "jupyter", "PyQt5", "PyQt6", "PySide6", "tkinter"])
pyz = PYZ(a.pure)
# Retain all runtime hooks for both bootloaders, then execute exactly one entry.
hooks, entries = a.scripts[:-2], a.scripts[-2:]
assert [item[0] for item in entries] == ["gui_entry", "mcp_entry"]

def executable(name, console):
    return EXE(pyz, hooks + [entries[int(console)]], [], exclude_binaries=True,
               name=name, console=console, icon=str(root / icon), upx=False)

gui = executable("ForgeLab-Next", False)
mcp = executable("ForgeLab-MCP", True)
coll = COLLECT(gui, mcp, a.binaries, a.datas, upx=False, name="ForgeLab-Next")
