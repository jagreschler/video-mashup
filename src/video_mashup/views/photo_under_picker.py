from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QWidget

from video_mashup.value_objects.plan_defaults import PlanDefaults

_DEFAULTS = PlanDefaults()


class PhotoUnderPicker(QWidget):
    def __init__(self, parent: QWidget | None = None, on_changed=None) -> None:
        super().__init__(parent)
        self._on_changed = on_changed
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.setLayout(row)
        row.addWidget(QLabel("Photos for cuts under"))
        self._input = QLineEdit()
        self._input.setObjectName("photo_under")
        default_text = str(_DEFAULTS.photo_under)
        if default_text.endswith(".0"):
            default_text = default_text[:-2]
        self._input.setText(default_text)
        self._input.setMaximumWidth(56)
        self._input.textChanged.connect(self._changed)
        row.addWidget(self._input)
        row.addWidget(QLabel("s"))
        row.addStretch()

    def text(self) -> str:
        value = self._input.text()
        return value

    def set_text(self, *, text: str) -> None:
        self._input.setText(text)

    def _changed(self, _text: str) -> None:
        if self._on_changed is None:
            return
        self._on_changed()
