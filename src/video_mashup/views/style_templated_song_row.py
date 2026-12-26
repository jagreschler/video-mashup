from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QTableWidgetItem


class StyleTemplatedSongRow:
    def call(self, *, title_item: QTableWidgetItem, length_item: QTableWidgetItem) -> None:
        background = QBrush(QColor("#e6f4ea"))
        foreground = QBrush(QColor("#133a1b"))
        title_item.setBackground(background)
        title_item.setForeground(foreground)
        length_item.setBackground(background)
        length_item.setForeground(foreground)
