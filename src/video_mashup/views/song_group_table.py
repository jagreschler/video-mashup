from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QSizePolicy, QTableWidget, QTableWidgetItem,
)

from video_mashup.presenters.format_length import FormatLength
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.style_templated_song_row import StyleTemplatedSongRow


class _SongTable(QTableWidget):
    def __init__(self, *, hint_height: int) -> None:
        super().__init__(0, 2)
        self._hint_height = hint_height

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        hint.setHeight(self._hint_height)
        return hint


class SongGroupTable:
    def build(
        self, *, object_name: str, minimum_height: int | None = None,
        visible_rows: int | None = None, maximum_height: int | None = None,
    ) -> QTableWidget:
        table = self._new_table(visible_rows=visible_rows)
        table.setObjectName(object_name)
        table.setHorizontalHeaderLabels(["Song", "Length"])
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vertical = table.verticalHeader()
        vertical.setVisible(False)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        if minimum_height is not None:
            table.setMinimumHeight(minimum_height)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table.setSizePolicy(policy)
        if maximum_height is not None:
            table.setMaximumHeight(maximum_height)
        return table

    def _new_table(self, *, visible_rows: int | None) -> QTableWidget:
        if visible_rows is None:
            table = QTableWidget(0, 2)
            return table
        probe = QTableWidget(0, 2)
        probe.setHorizontalHeaderLabels(["Song", "Length"])
        vertical = probe.verticalHeader()
        vertical.setVisible(False)
        hint_height = self._height_for_rows(table=probe, rows=visible_rows)
        probe.deleteLater()
        table = _SongTable(hint_height=hint_height)
        return table

    def _height_for_rows(self, *, table: QTableWidget, rows: int) -> int:
        table.ensurePolished()
        header = table.horizontalHeader()
        header_height = header.sizeHint().height()
        row_height = table.verticalHeader().defaultSectionSize()
        frame = table.frameWidth() * 2
        height = header_height + rows * row_height + frame
        return height

    def fill(self, *, table: QTableWidget, groups: tuple[SongGroup, ...]) -> None:
        table.setRowCount(0)
        formatter = FormatLength()
        for group in groups:
            row = table.rowCount()
            table.insertRow(row)
            title_item = QTableWidgetItem(group.title)
            left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            title_item.setTextAlignment(left)
            length = formatter.call(seconds=group.default_song.duration_seconds)
            length_item = QTableWidgetItem(length)
            right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            length_item.setTextAlignment(right)
            table.setItem(row, 0, title_item)
            table.setItem(row, 1, length_item)
            if group.has_template is True:
                styler = StyleTemplatedSongRow()
                styler.call(title_item=title_item, length_item=length_item)
