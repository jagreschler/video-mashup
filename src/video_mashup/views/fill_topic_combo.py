from PySide6.QtWidgets import QComboBox

from video_mashup.presenters.format_amount import FormatAmount


class FillTopicCombo:
    def call(
        self, *, combo: QComboBox, topics: tuple[tuple[str, int], ...], current: str | None = None,
    ) -> None:
        combo.clear()
        amount = FormatAmount()
        for name, count in topics:
            videos = amount.call(count=count, singular="video", plural="videos")
            combo.addItem(f"{name} ({videos})", name)
        if current is None:
            return
        index = combo.findData(current)
        if index >= 0:
            combo.setCurrentIndex(index)
