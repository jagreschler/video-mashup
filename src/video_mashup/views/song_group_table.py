from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QSizePolicy, QTableWidget, QTableWidgetItem,
)

from video_mashup.presenters.format_length import FormatLength
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.style_templated_song_row import StyleTemplatedSongRow


class SongGroupTable:
    def build(
        self, *, object_name: str, minimum_height: int, maximum_height: int | None = None,
    ) -> QTableWidget:
        table = QTableWidget(0, 2)
        table.setObjectName(object_name)
        table.setMinimumHeight(minimum_height)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table.setSizePolicy(policy)
        if maximum_height is not None:
            table.setMaximumHeight(maximum_height)
        table.setHorizontalHeaderLabels(["Song", "Length"])
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vertical = table.verticalHeader()
        vertical.setVisible(False)
        vertical.setDefaultSectionSize(22)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        return table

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
