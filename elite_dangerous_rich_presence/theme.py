from pathlib import Path
from typing import Final

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


COLORS: Final[dict[str, str]] = {
    "background": "#191A1C",
    "sidebar": "#202123",
    "surface": "#252629",
    "hover": "#2E3034",
    "border": "#383A40",
    "text": "#F0F0F2",
    "disabled_text": "#777982",
    "disabled_border": "#303136",
    "text_secondary": "#A1A1AA",
    "accent": "#90B9EF",
    "accent_hover": "#B3CFF5",
    "selection": "#303B49",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "error": "#EF4444",
}


def build_palette() -> QPalette:
    palette = QPalette()
    role = QPalette.ColorRole

    roles = {
        role.Window: "background",
        role.WindowText: "text",
        role.Base: "surface",
        role.AlternateBase: "sidebar",
        role.Text: "text",
        role.Button: "surface",
        role.ButtonText: "text",
        role.BrightText: "text",
        role.Highlight: "selection",
        role.HighlightedText: "text",
        role.Link: "accent",
        role.LinkVisited: "accent",
        role.ToolTipBase: "surface",
        role.ToolTipText: "text",
        role.PlaceholderText: "text_secondary",
        role.Light: "hover",
        role.Midlight: "border",
        role.Mid: "border",
        role.Dark: "sidebar",
        role.Shadow: "background",
    }

    for color_role, color_name in roles.items():
        palette.setColor(
            color_role,
            QColor(COLORS[color_name]),
        )

    for color_role in (
        role.WindowText,
        role.Text,
        role.ButtonText,
    ):
        palette.setColor(
            QPalette.ColorGroup.Disabled,
            color_role,
            QColor(COLORS["text_secondary"]),
        )

    return palette


def load_stylesheet() -> str:
    path = Path(__file__).with_name("styles.qss")
    stylesheet = path.read_text(encoding="utf-8")

    for name, color in COLORS.items():
        stylesheet = stylesheet.replace(
            f"@{name}@",
            color,
        )

    checkbox_path = (
        Path(__file__).resolve().parent
        / "ui_assets"
        / "checkbox_checked.svg"
    )

    stylesheet = stylesheet.replace(
        "@checkbox_checked@",
        checkbox_path.as_posix(),
    )

    stylesheet = stylesheet.replace(
        "@checkbox_unchecked@",
        checkbox_path.with_name("checkbox_unchecked.svg").as_posix(),
    )

    stylesheet = stylesheet.replace(
        "@checkbox_hover@",
        checkbox_path.with_name("checkbox_hover.svg").as_posix(),
    )

    for asset in (
        "checkbox_checked_hover",
        "checkbox_disabled_unchecked",
        "checkbox_disabled_checked",
    ):
        stylesheet = stylesheet.replace(
            f"@{asset}@",
            checkbox_path.with_name(f"{asset}.svg").as_posix(),
        )

    return stylesheet


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    app.setPalette(build_palette())
    app.setStyleSheet(load_stylesheet())