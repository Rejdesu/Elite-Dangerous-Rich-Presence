from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from elite_dangerous_rich_presence import __version__
from elite_dangerous_rich_presence.widgets import (
    PageHeader,
    SectionCard,
    SecondaryText,
)


class AboutOptions(QWidget):
    def __init__(self, icon: QIcon, parent=None):
        super().__init__(parent)

        self.icon = icon
        self.build_interface()

    def build_interface(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(12)
        layout.setSizeConstraint(
            QLayout.SizeConstraint.SetMinimumSize
        )

        layout.addWidget(PageHeader("About"))
        layout.addSpacing(4)

        # Application information
        application = SectionCard()

        header = QHBoxLayout()
        header.setSpacing(16)

        icon = QLabel()
        icon.setFixedSize(64, 64)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setPixmap(self.icon.pixmap(64, 64))

        information = QVBoxLayout()
        information.setSpacing(6)

        name = QLabel("Elite Dangerous Rich Presence")
        name.setObjectName("cardHeading")
        name.setWordWrap(True)

        version = QLabel(
            f"Version {__version__} · Linux Edition"
        )
        version.setObjectName("aboutVersion")

        description = SecondaryText(
            "Display your in-game activity through "
            "Discord Rich Presence."
        )

        information.addWidget(name)
        information.addWidget(version)
        information.addWidget(description)

        header.addWidget(icon)
        header.addLayout(information, 1)

        application.addLayout(header)
        layout.addWidget(application)

        # Development
        development = SectionCard("Development")

        development.addLayout(
            self.link_row(
                "Original developer",
                "VeeLume",
                "https://github.com/VeeLume",
            )
        )

        development.addWidget(self.separator())

        development.addLayout(
            self.link_row(
                "Linux port",
                "Rejdesu",
                "https://github.com/Rejdesu",
            )
        )

        layout.addWidget(development)

        # Project links
        links = SectionCard("Project Links")

        links.addWidget(
            self.link(
                "Linux fork",
                "https://github.com/Rejdesu/"
                "Elite-Dangerous-Rich-Presence",
            )
        )

        links.addWidget(self.separator())

        links.addWidget(
            self.link(
                "Original repository",
                "https://github.com/VeeLume/"
                "Elite-Dangerous-Rich-Presence",
            )
        )

        layout.addWidget(links)

        # Software license
        license_card = SectionCard("Software License")

        license_name = QLabel("MIT License")
        license_name.setObjectName("cardHeading")

        license_card.addWidget(license_name)
        license_card.addWidget(
            QLabel("Copyright (c) 2019 VeeLume")
        )
        license_card.addWidget(
            SecondaryText(
                "The software is licensed under the MIT License. "
                "Third-party artwork remains subject to its "
                "respective rights and usage terms."
            )
        )

        layout.addWidget(license_card)

        # Artwork attribution
        artwork = SectionCard("Artwork Attribution")

        artwork.addWidget(
            SecondaryText(
                "Elite Dangerous Rich Presence was created using "
                "assets and imagery from Elite Dangerous, with the "
                "permission of Frontier Developments plc, for "
                "non-commercial purposes. It is not endorsed by nor "
                "reflects the views or opinions of Frontier "
                "Developments and no employee of Frontier "
                "Developments was involved in the making of it."
            )
        )

        artwork.addWidget(
            self.link(
                "Elite Dangerous Media Usage Rules",
                "https://forums.frontier.co.uk/threads/"
                "elite-dangerous-media-usage-rules.510879/",
            )
        )

        layout.addWidget(artwork)
        layout.addStretch()

        scroll.setWidget(page)
        outer_layout.addWidget(scroll)

    @staticmethod
    def separator():
        separator = QFrame()
        separator.setObjectName("cardSeparator")
        separator.setFixedHeight(1)
        return separator

    @staticmethod
    def link(text, url):
        label = QLabel(f'<a href="{url}">{text}</a>')
        label.setOpenExternalLinks(True)
        label.setWordWrap(True)
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        label.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        return label

    def link_row(self, title, text, url):
        row = QHBoxLayout()
        row.setSpacing(12)

        row.addWidget(QLabel(title))
        row.addStretch()
        row.addWidget(self.link(text, url))

        return row
