# -*- mode: python ; coding: utf-8 -*-
import os
import importlib.util
from PyInstaller.utils.hooks import copy_metadata, collect_all, collect_submodules

def get_package_path(package_name):
    try:
        spec = importlib.util.find_spec(package_name)
        if spec and spec.origin:
            return os.path.dirname(spec.origin)
    except Exception:
        pass
    return None

hiddenimports = [
    "streamlit",
    "streamlit.web",
    "streamlit.runtime",
    "streamlit.runtime.scriptrunner",
    "streamlit.runtime.runtime",
    "streamlit.config",
    "jinja2",
    "jinja2.meta",
    "markupsafe",
    "requests",
]

datas = [
    ("app.py", "."),
]

# ----------------------------
# Pacotes principais do projeto
# ----------------------------
for pkg in (
    "streamlit",
    "jinja2",
    "pandas",
    "openpyxl",
    "requests",
):
    hi, d, _ = collect_all(pkg)
    for item in hi:
        if isinstance(item, str):
            hiddenimports.append(item)
    datas += d

    pkg_path = get_package_path(pkg)
    if pkg_path:
        datas.append((pkg_path, pkg))

# ----------------------------
# Metadata importante
# ----------------------------
datas += copy_metadata("streamlit")
datas += copy_metadata("jinja2")
datas += copy_metadata("pandas")
datas += copy_metadata("requests")

# ----------------------------
# Sanitização final
# ----------------------------
hiddenimports = list(set([str(h) for h in hiddenimports if isinstance(h, str)]))


# ----------------------------
# Analysis
# ----------------------------
a = Analysis(
    ["run_app.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SmsApp",
    debug=False,
    strip=False,
    upx=True,
    console=False,  # ✅ APP COM UI
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="SmsApp",
)
