from pathlib import Path

ROOT = Path(SPECPATH)
PACKAGE = ROOT / "elite_dangerous_rich_presence"

datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "elite-dangerous-clean.ico"), "."),
    (str(PACKAGE / "vessels.json"), "elite_dangerous_rich_presence"),
    (str(PACKAGE / "styles.qss"), "elite_dangerous_rich_presence"),
    (str(PACKAGE / "ui_assets"), "elite_dangerous_rich_presence/ui_assets"),
]

a = Analysis(
    [str(PACKAGE / "__main__.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
    ],
    noarchive=False,
)

# EDRP uses Qt Widgets and does not require PDF rendering,
# Qt Quick, QML, or the optional Qt virtual keyboard.
excluded_plugins = {
    "libqpdf.so",
    "libqtvirtualkeyboardplugin.so",
}

excluded_prefixes = (
    "libQt6Pdf",
    "libQt6Quick",
    "libQt6Qml",
    "libQt6VirtualKeyboard",
)


def filter_entries(entries):
    retained = []

    for entry in entries:
        filename = Path(entry[0]).name

        if (
            filename in excluded_plugins
            or filename.startswith(excluded_prefixes)
        ):
            print(f"Excluding optional Qt component: {entry[0]}")
            continue

        retained.append(entry)

    return retained


a.binaries = filter_entries(a.binaries)
a.datas = filter_entries(a.datas)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="edrp",
    debug=False,
    strip=False,
    upx=False,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="EDRP",
)