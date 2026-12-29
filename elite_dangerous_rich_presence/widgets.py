from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class SectionCard(QFrame):
    def __init__(
        self,
        title: str = "",
        description: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self.setObjectName("sectionCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        if title:
            heading = QLabel(title)
            heading.setObjectName("cardHeading")
            heading.setWordWrap(True)
            layout.addWidget(heading)

        if description:
            label = QLabel(description)
            label.setObjectName("secondaryText")
            label.setWordWrap(True)
            layout.addWidget(label)

        if title or description:
            separator = QFrame()
            separator.setObjectName("cardSeparator")
            separator.setFixedHeight(1)
            layout.addWidget(separator)

        self.content = QVBoxLayout()
        self.content.setSpacing(10)
        layout.addLayout(self.content)

    def addWidget(self, widget: QWidget):
        self.content.addWidget(widget)

    def addLayout(self, layout):
        self.content.addLayout(layout)


class PageHeading(QLabel):
    def __init__(self, text: str):
        super().__init__(text)
        self.setObjectName("pageHeading")


class SecondaryText(QLabel):
    def __init__(self, text: str):
        super().__init__(text)
        self.setObjectName("secondaryText")
        self.setWordWrap(True)


class PageHeader(QWidget):
    def __init__(
        self,
        title: str,
        description: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        layout.addWidget(PageHeading(title))

        if description:
            layout.addWidget(SecondaryText(description))


class ScrollSafeComboBox(QComboBox):
    """Prevent accidental selection changes while scrolling."""

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()
