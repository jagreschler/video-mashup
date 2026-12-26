from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class SeamlessVideoTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        self.setLayout(layout)
        label = QLabel("Seamless video mash-ups without a song are coming next.")
        label.setObjectName("seamless_placeholder")
        label.setWordWrap(True)
        layout.addWidget(label)
        layout.addStretch()
