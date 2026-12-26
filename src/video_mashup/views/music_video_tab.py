import sqlite3

from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog
from video_mashup.views.output_folder_picker import OutputFolderPicker
from video_mashup.views.shape_choice import ShapeChoice
from video_mashup.views.song_picker import SongPicker
from video_mashup.views.source_picker import SourcePicker


class MusicVideoTab(QWidget):
    def __init__(
        self, *, db_path: str, choices: UiChoices, output_folder: str = ".",
        confirm_dialog: ConfirmDialog | None = None, choose_output_folder=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._output_folder = output_folder
        self._choose_output_folder = choose_output_folder
        self._confirm = confirm_dialog
        if self._confirm is None:
            self._confirm = ConfirmDialog()
        self._build(choices=choices)

    def reload_songs(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        self._song.set_song_groups(song_groups=song_groups)

    def _build(self, *, choices: UiChoices) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.setLayout(layout)
        self._source = SourcePicker(topics=choices.topics, videos=choices.videos)
        self._song = SongPicker(song_groups=choices.song_groups)
        layout.addWidget(QLabel("Source"))
        layout.addWidget(self._source)
        layout.addWidget(QLabel("Song"))
        layout.addWidget(self._song, 1)
        self._shape = ShapeChoice(landscape_name="landscape", portrait_name="portrait")
        layout.addWidget(self._shape)
        self._dates = QCheckBox("Different dates")
        self._dates.setObjectName("different_dates")
        layout.addWidget(self._dates)
        layout.addWidget(QLabel("Output folder"))
        self._output = OutputFolderPicker(
            initial_folder=self._output_folder, input_name="output_folder",
            button_name="choose_output_folder", choose_folder=self._choose_output_folder,
        )
        layout.addWidget(self._output)
        make = QPushButton("Make")
        make.setObjectName("make")
        make.clicked.connect(self._make)
        layout.addWidget(make)
        self._status = QLabel("")
        self._status.setObjectName("status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

    def _make(self) -> None:
        topic = self._source.selected_topic()
        video_names = self._source.selected_video_names()
        song_name = self._song.selected_song_name()
        if song_name is None or (topic is None and len(video_names) == 0):
            self._status.setText("Choose a source and song before making a mash-up.")
            return
        orientation = self._shape.orientation()
        different_dates = self._dates.isChecked()
        if different_dates is True:
            allowed = self._confirm_dates(topic=topic, video_names=video_names, orientation=orientation)
            if allowed is False:
                return
        self._write(
            topic=topic, video_names=video_names, song_name=song_name,
            orientation=orientation, different_dates=different_dates,
        )

    def _confirm_dates(self, *, topic: str | None, video_names: tuple[str, ...], orientation: str) -> bool:
        checker = NeedsDateWarning()
        needed = checker.call(
            db_path=self._db_path, topic=topic, orientation=orientation, video_names=video_names,
        )
        if needed is False:
            return True
        message = "Different dates won't do anything. Every video of that shape has the same date."
        return self._confirm.call(parent=self, message=message, button="Make it anyway")

    def _write(
        self, *, topic: str | None, video_names: tuple[str, ...], song_name: str,
        orientation: str, different_dates: bool,
    ) -> None:
        try:
            try:
                made = self._make_mashup(
                    topic=topic, video_names=video_names, song_name=song_name,
                    orientation=orientation, different_dates=different_dates, allow_shorter=False,
                )
            except NotEnoughContentError as error:
                shorter = self._confirm_short(error=error)
                if shorter is False:
                    return
                made = self._make_mashup(
                    topic=topic, video_names=video_names, song_name=song_name,
                    orientation=orientation, different_dates=different_dates, allow_shorter=True,
                )
        except (RuntimeError, OSError, ValueError, sqlite3.Error) as error:
            self._status.setText(str(error))
            return
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        amount = FormatAmount()
        clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
        self._status.setText(f"Made {song_name} ({clips}, {length}) -> {made.output_path}")

    def _confirm_short(self, *, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        return self._confirm.call(parent=self, message=message, button="Make the shorter one")

    def _make_mashup(
        self, *, topic: str | None, video_names: tuple[str, ...], song_name: str,
        orientation: str, different_dates: bool, allow_shorter: bool,
    ):
        maker = MakeMashup()
        output_folder = self._output.folder()
        return maker.call(
            db_path=self._db_path, output_folder=output_folder, topic=topic, song_name=song_name,
            orientation=orientation, different_dates=different_dates, allow_shorter=allow_shorter,
            video_names=video_names,
        )
