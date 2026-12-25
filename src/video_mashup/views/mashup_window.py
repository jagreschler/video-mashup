import sqlite3

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QRadioButton, QVBoxLayout, QWidget,
)

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog


class MashupWindow(QWidget):
    def __init__(
        self, *, db_path: str, choices: UiChoices, output_folder: str = ".",
        confirm_dialog: ConfirmDialog | None = None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._output_folder = output_folder
        self._confirm = confirm_dialog
        if self._confirm is None:
            self._confirm = ConfirmDialog()
        self.setWindowTitle("Video Mash-up")
        self.setFixedWidth(520)
        self._build(choices=choices)

    def _build(self, *, choices: UiChoices) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.setLayout(layout)
        self._source = QComboBox()
        self._source.setObjectName("source")
        self._fill_sources(choices=choices)
        self._song = QComboBox()
        self._song.setObjectName("song")
        self._fill_songs(choices=choices)
        layout.addWidget(QLabel("Source"))
        layout.addWidget(self._source)
        layout.addWidget(QLabel("Song"))
        layout.addWidget(self._song)
        shape_row = self._shape_row()
        layout.addLayout(shape_row)
        make = QPushButton("Make")
        make.setObjectName("make")
        make.clicked.connect(self._make)
        layout.addWidget(make)
        self._status = QLabel("")
        self._status.setObjectName("status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

    def _shape_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._landscape = QRadioButton("Landscape")
        self._landscape.setObjectName("landscape")
        self._landscape.setChecked(True)
        self._portrait = QRadioButton("Portrait")
        self._portrait.setObjectName("portrait")
        self._dates = QCheckBox("Different dates")
        self._dates.setObjectName("different_dates")
        row.addWidget(QLabel("Shape"))
        row.addWidget(self._landscape)
        row.addWidget(self._portrait)
        row.addWidget(self._dates)
        row.addStretch()
        return row

    def _fill_sources(self, *, choices: UiChoices) -> None:
        amount = FormatAmount()
        for name, count in choices.topics:
            videos = amount.call(count=count, singular="video", plural="videos")
            self._source.addItem(f"{name} ({videos})", (name, None))
            folders = choices.folders.get(name, ())
            for folder in folders:
                folder_videos = amount.call(count=len(folder.video_paths), singular="video", plural="videos")
                self._source.addItem(f"  {folder.name} ({folder_videos})", (name, folder.name))

    def _fill_songs(self, *, choices: UiChoices) -> None:
        formatter = FormatLength()
        for song in choices.songs:
            length = formatter.call(seconds=song.duration_seconds)
            self._song.addItem(f"{song.name} ({length})", song.name)

    def _make(self) -> None:
        source = self._source.currentData()
        song_name = self._song.currentData()
        if source is None or song_name is None:
            self._status.setText("Scan videos and songs before making a mash-up.")
            return
        topic, folder = source
        orientation = "landscape"
        if self._portrait.isChecked() is True:
            orientation = "portrait"
        different_dates = self._dates.isChecked()
        if different_dates is True:
            allowed = self._confirm_dates(topic=topic, folder=folder, orientation=orientation)
            if allowed is False:
                return
        self._write(topic=topic, folder=folder, song_name=song_name, orientation=orientation, different_dates=different_dates)

    def _confirm_dates(self, *, topic: str, folder: str | None, orientation: str) -> bool:
        checker = NeedsDateWarning()
        needed = checker.call(db_path=self._db_path, topic=topic, folder=folder, orientation=orientation)
        if needed is False:
            return True
        message = "Different dates won't do anything. Every video of that shape has the same date."
        return self._confirm.call(parent=self, message=message, button="Make it anyway")

    def _write(self, *, topic: str, folder: str | None, song_name: str, orientation: str, different_dates: bool) -> None:
        try:
            made = self._make_mashup(
                topic=topic, folder=folder, song_name=song_name, orientation=orientation,
                different_dates=different_dates, allow_shorter=False,
            )
        except NotEnoughContentError as error:
            shorter = self._confirm_short(error=error)
            if shorter is False:
                return
            try:
                made = self._make_mashup(
                    topic=topic, folder=folder, song_name=song_name, orientation=orientation,
                    different_dates=different_dates, allow_shorter=True,
                )
            except (RuntimeError, OSError, ValueError, sqlite3.Error) as shorter_error:
                self._status.setText(str(shorter_error))
                return
        except (RuntimeError, OSError, ValueError, sqlite3.Error) as error:
            self._status.setText(str(error))
            return
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        self._status.setText(f"Made {song_name} ({made.shot_count} clips, {length}) -> {made.output_path}")

    def _confirm_short(self, *, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        return self._confirm.call(parent=self, message=message, button="Make the shorter one")

    def _make_mashup(self, *, topic: str, folder: str | None, song_name: str, orientation: str, different_dates: bool, allow_shorter: bool):
        maker = MakeMashup()
        return maker.call(
            db_path=self._db_path, output_folder=self._output_folder, topic=topic, song_name=song_name,
            orientation=orientation, folder=folder, different_dates=different_dates, allow_shorter=allow_shorter,
        )
