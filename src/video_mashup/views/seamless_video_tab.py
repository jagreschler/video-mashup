from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.make_seamless_mashup import MakeSeamlessMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.repositories.no_ui_preferences import NoUiPreferences
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog
from video_mashup.views.length_picker import LengthPicker
from video_mashup.views.output_folder_picker import OutputFolderPicker
from video_mashup.views.seamless_topic_counts import seamless_topic_counts
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.shape_choice import ShapeChoice
from video_mashup.views.source_picker import SourcePicker
from video_mashup.views.status_bar import StatusBar
from video_mashup.views.tab_make_runner import TabMakeRunner
from video_mashup.views.titled_section import TitledSection


class SeamlessVideoTab(QWidget):
    def __init__(
        self, *, db_path: str, choices: UiChoices, output_folder: str = ".",
        confirm_dialog: ConfirmDialog | None = None, choose_output_folder=None,
        status_bar: StatusBar | None = None, preferences=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._output_folder = output_folder
        self._choose_output_folder = choose_output_folder
        self._preferences = preferences
        if self._preferences is None:
            self._preferences = NoUiPreferences()
        self._status_bar = status_bar
        self._confirm = confirm_dialog
        if self._confirm is None:
            self._confirm = ConfirmDialog()
        self._build(choices=choices)

    def reload_groups(self, *, groups: tuple[str, ...]) -> None:
        loader = LoadUiChoices()
        choices = loader.call(db_path=self._db_path)
        topics = seamless_topic_counts(groups=groups, topics=choices.topics)
        self._source.set_library(topics=topics, videos=choices.videos)

    def _build(self, *, choices: UiChoices) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        self.setLayout(layout)
        self._source = SourcePicker(topics=choices.topics, videos=choices.videos)
        self._dates = QCheckBox("Different dates")
        self._dates.setObjectName("seamless_different_dates")
        sources = TitledSection(title="Sources")
        sources.add(widget=self._source)
        sources.add(widget=self._dates)
        self._length = LengthPicker()
        length = TitledSection(title="Length")
        length.add(widget=self._length)
        self._shape = ShapeChoice(landscape_name="seamless_landscape", portrait_name="seamless_portrait")
        orientation = TitledSection(title="Orientation")
        orientation.add(widget=self._shape)
        output_folder = self._preferences.seamless_output_folder(default=self._output_folder)
        save_output = lambda folder: self._preferences.save_seamless_output_folder(folder=folder)
        self._output = OutputFolderPicker(
            initial_folder=output_folder, input_name="seamless_output_folder",
            button_name="seamless_choose_output_folder", choose_folder=self._choose_output_folder,
            on_changed=save_output,
        )
        output = TitledSection(title="Output")
        output.add(widget=self._output)
        splitter = SectionSplitter(object_name="seamless_sections")
        splitter.add(widget=sources)
        splitter.add(widget=length)
        splitter.add(widget=orientation)
        splitter.add(widget=output)
        layout.addWidget(splitter, 1)
        self._make_button = QPushButton("Make")
        self._make_button.setObjectName("seamless_make")
        self._make_button.clicked.connect(self._make)
        layout.addWidget(self._make_button)
        self._status = QLabel("")
        self._status.setObjectName("seamless_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._runner = TabMakeRunner(
            button=self._make_button, status=self._status, status_bar=self._status_bar,
            confirm_short=self._confirm_short, parent=self,
        )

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
        self._topic = topic
        self._video_names = video_names
        self._orientation = orientation
        self._different_dates = different_dates
        self._target_length = self._length.seconds()
        self._chosen_output = self._output.folder()
        self._runner.start(
            label="Preparing seamless video...", work=self._run_make, on_done=self._show_made,
        )

    def _confirm_dates(self, *, topic: str | None, video_names: tuple[str, ...], orientation: str) -> bool:
        checker = NeedsDateWarning()
        needed = checker.call(
            db_path=self._db_path, topic=topic, orientation=orientation, video_names=video_names,
        )
        if needed is False:
            return True
        message = "Different dates won't do anything. Every video of that orientation has the same date."
        allowed = self._confirm.call(parent=self, message=message, button="Make it anyway")
        return allowed

    def _run_make(self, report, allow_shorter: bool):
        maker = MakeSeamlessMashup()
        output_folder = self._chosen_output
        made = maker.call(
            db_path=self._db_path, output_folder=output_folder, topic=self._topic,
            orientation=self._orientation, different_dates=self._different_dates,
            target_length=self._target_length, allow_shorter=allow_shorter,
            video_names=self._video_names, on_progress=report,
        )
        return made

    def _show_made(self, made) -> None:
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        amount = FormatAmount()
        clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
        self._status.setText(f"Made seamless mash-up ({clips}, {length}) -> {made.output_path}")

    def _confirm_short(self, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        allowed = self._confirm.call(parent=self, message=message, button="Make the shorter one")
        return allowed
