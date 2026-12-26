import sqlite3

from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from video_mashup.commands.make_seamless_mashup import MakeSeamlessMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog
from video_mashup.views.output_folder_picker import OutputFolderPicker
from video_mashup.views.shape_choice import ShapeChoice
from video_mashup.views.source_picker import SourcePicker


class SeamlessVideoTab(QWidget):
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

    def _build(self, *, choices: UiChoices) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.setLayout(layout)
        self._source = SourcePicker(topics=choices.topics, videos=choices.videos)
        layout.addWidget(QLabel("Source"))
        layout.addWidget(self._source)
        length_row = self._length_row()
        layout.addLayout(length_row)
        self._shape = ShapeChoice(landscape_name="seamless_landscape", portrait_name="seamless_portrait")
        layout.addWidget(self._shape)
        self._dates = QCheckBox("Different dates")
        self._dates.setObjectName("seamless_different_dates")
        layout.addWidget(self._dates)
        layout.addWidget(QLabel("Output folder"))
        self._output = OutputFolderPicker(
            initial_folder=self._output_folder, input_name="seamless_output_folder",
            button_name="seamless_choose_output_folder", choose_folder=self._choose_output_folder,
        )
        layout.addWidget(self._output)
        make = QPushButton("Make")
        make.setObjectName("seamless_make")
        make.clicked.connect(self._make)
        layout.addWidget(make)
        self._status = QLabel("")
        self._status.setObjectName("seamless_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

    def _length_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._length = QSpinBox()
        self._length.setObjectName("seamless_length")
        self._length.setRange(5, 3600)
        self._length.setValue(30)
        self._length.setSuffix(" s")
        row.addWidget(QLabel("Length"))
        row.addWidget(self._length)
        row.addStretch()
        return row

    def _make(self) -> None:
        topic = self._source.selected_topic()
        video_names = self._source.selected_video_names()
        if topic is None and len(video_names) == 0:
            self._status.setText("Choose a source before making a mash-up.")
            return
        orientation = self._shape.orientation()
        different_dates = self._dates.isChecked()
        if different_dates is True:
            allowed = self._confirm_dates(topic=topic, video_names=video_names, orientation=orientation)
            if allowed is False:
                return
        self._write(
            topic=topic, video_names=video_names, orientation=orientation, different_dates=different_dates,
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
        self, *, topic: str | None, video_names: tuple[str, ...], orientation: str, different_dates: bool,
    ) -> None:
        target_length = float(self._length.value())
        try:
            try:
                made = self._make_mashup(
                    topic=topic, video_names=video_names, orientation=orientation,
                    different_dates=different_dates, target_length=target_length, allow_shorter=False,
                )
            except NotEnoughContentError as error:
                shorter = self._confirm_short(error=error)
                if shorter is False:
                    return
                made = self._make_mashup(
                    topic=topic, video_names=video_names, orientation=orientation,
                    different_dates=different_dates, target_length=target_length, allow_shorter=True,
                )
        except (RuntimeError, OSError, ValueError, sqlite3.Error) as error:
            self._status.setText(str(error))
            return
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        amount = FormatAmount()
        clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
        self._status.setText(f"Made seamless mash-up ({clips}, {length}) -> {made.output_path}")

    def _confirm_short(self, *, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        return self._confirm.call(parent=self, message=message, button="Make the shorter one")

    def _make_mashup(
        self, *, topic: str | None, video_names: tuple[str, ...], orientation: str,
        different_dates: bool, target_length: float, allow_shorter: bool,
    ):
        maker = MakeSeamlessMashup()
        output_folder = self._output.folder()
        return maker.call(
            db_path=self._db_path, output_folder=output_folder, topic=topic,
            orientation=orientation, different_dates=different_dates, target_length=target_length,
            allow_shorter=allow_shorter, video_names=video_names,
        )
