# pyinstaller meta.spec
from PyInstaller.building.build_main import Analysis, PYZ, EXE

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[
        ("config", "config"),          # theme.json, blocks.json, texts/ y report/
        ("app/web/static", "app/web/static"),   # interfaz web
    ],
    hiddenimports=[
        "customtkinter",
        "webview.platforms.edgechromium",
        "clr",
        "pygeoprocessing.routing",
        "osgeo.gdal",
        "h5py",
        "PIL",
        "numpy",
        "scipy.io",
        "matplotlib.backends.backend_agg",
    ],
    hookspath=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="MetaVWBA",
    debug=False,
    console=False,                     # sin ventana de consola
    icon=None,                         # reemplazar con ruta al .ico cuando exista
)
