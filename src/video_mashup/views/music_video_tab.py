from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.find_group_topic_counts import FindGroupTopicCounts
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog
from video_mashup.views.output_folder_picker import OutputFolderPicker
from video_mashup.views.photo_fill_controls import PhotoFillControls
from video_mashup.views.shape_choice import ShapeChoice
from video_mashup.views.song_picker import SongPicker
from video_mashup.views.source_picker import SourcePicker
from video_mashup.views.status_bar import StatusBar
from video_mashup.views.tab_make_runner import TabMakeRunner
from video_mashup.views.titled_section import TitledSection
from video_mashup.views.warning_dialog import WarningDialog


class MusicVideoTab(QWidget):
    def __init__(
        self, *, db_path: str, choices: UiChoices, output_folder: str = ".",
        confirm_dialog: ConfirmDialog | None = None, choose_output_folder=None,
        status_bar: StatusBar | None = None, choose_photo_folder=None, warn=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._output_folder = output_folder
        self._choose_output_folder = choose_output_folder
        self._choose_photo_folder = choose_photo_folder
        self._status_bar = status_bar
        self._confirm = confirm_dialog
        if self._confirm is None:
            self._confirm = ConfirmDialog()
        self._warn = warn
        if self._warn is None:
            dialog = WarningDialog()
            dialog.bind(parent=self)
            self._warn = dialog.call
        self._build(choices=choices)

    def reload_songs(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        self._song.set_song_groups(song_groups=song_groups)

    def reload_groups(self, *, groups: tuple[str, ...]) -> None:
        loader = LoadUiChoices()
        choices = loader.call(db_path=self._db_path)
        finder = FindGroupTopicCounts()
        topics = finder.call(groups=groups, topics=choices.topics)
        self._source.set_library(topics=topics, videos=choices.videos)

    def _build(self, *, choices: UiChoices) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.setLayout(layout)
        self._source = SourcePicker(topics=choices.topics, videos=choices.videos)
        self._song = SongPicker(song_groups=choices.song_groups)
        TitledSection.place_around(layout=layout, title="Sources", widgets=(self._source,))
        TitledSection.place_around(
            layout=layout, title="Song", widgets=(self._song,), stretch=1, section_stretch=1,
        )
        self._shape = ShapeChoice(landscape_name="landscape", portrait_name="portrait")
        self._dates = QCheckBox("Different dates")
        self._dates.setObjectName("different_dates")
        TitledSection.place_around(layout=layout, title="Orientation", widgets=(self._shape, self._dates))
        self._photos = PhotoFillControls(choose_folder=self._choose_photo_folder)
        TitledSection.place_around(layout=layout, title="Photos", widgets=(self._photos,))
        self._output = OutputFolderPicker(
            initial_folder=self._output_folder, input_name="output_folder",
            button_name="choose_output_folder", choose_folder=self._choose_output_folder,
        )
        TitledSection.place_around(layout=layout, title="Output", widgets=(self._output,))
        self._make_button = QPushButton("Make")
        self._make_button.setObjectName("make")
        self._make_button.clicked.connect(self._make)
        layout.addWidget(self._make_button)
        self._status = QLabel("")
        self._status.setObjectName("status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._runner = TabMakeRunner(
            button=self._make_button, status=self._status, status_bar=self._status_bar,
            confirm_short=self._confirm_short, parent=self, warn=self._warn,
        )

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
        photo_under = self._photos.checked_under(warn=self._warn)
        if photo_under is None:
            return
        self._topic = topic
        self._video_names = video_names
        self._song_name = song_name
        self._orientation = orientation
        self._different_dates = different_dates
        self._chosen_output = self._output.folder()
        self._photo_folders = self._photos.folders()
        self._photo_under_seconds = photo_under
        self._runner.start(label="Preparing music video...", work=self._run_make, on_done=self._show_made)

    def _confirm_dates(self, *, topic: str | None, video_names: tuple[str, ...], orientation: str) -> bool:
        checker = NeedsDateWarning()
        needed = checker.call(
            db_path=self._db_path, topic=topic, orientation=orientation, video_names=video_names,
        )
        if needed is False:
            return True
        message = "Different dates won't do anything. Every video of that orientation has the same date."
        return self._confirm.call(parent=self, message=message, button="Make it anyway")

    def _run_make(self, report, allow_shorter: bool):
        maker = MakeMashup()
        output_folder = self._chosen_output
        made = maker.call(
            db_path=self._db_path, output_folder=output_folder, topic=self._topic, song_name=self._song_name,
            orientation=self._orientation, different_dates=self._different_dates, allow_shorter=allow_shorter,
            video_names=self._video_names, on_progress=report,
            photo_folders=self._photo_folders, photo_under=self._photo_under_seconds,
        )
        return made

    def _show_made(self, made) -> None:
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        amount = FormatAmount()
        clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
        song_name = self._song_name
        self._status.setText(f"Made {song_name} ({clips}, {length}) -> {made.output_path}")

    def _confirm_short(self, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        return self._confirm.call(parent=self, message=message, button="Make the shorter one")
