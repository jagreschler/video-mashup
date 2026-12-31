from PySide6.QtWidgets import QCheckBox

from video_mashup.repositories.no_ui_preferences import NoUiPreferences
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.output_folder_picker import OutputFolderPicker
from video_mashup.views.photo_fill_controls import PhotoFillControls
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.shape_choice import ShapeChoice
from video_mashup.views.song_picker import SongPicker
from video_mashup.views.source_picker import SourcePicker
from video_mashup.views.titled_section import TitledSection


class MusicVideoSections:
    def __init__(
        self, *, choices: UiChoices, output_folder: str,
        choose_output_folder=None, choose_photo_folder=None, preferences=None,
    ) -> None:
        if preferences is None:
            preferences = NoUiPreferences()
        self.source = SourcePicker(topics=choices.topics, videos=choices.videos)
        self.song = SongPicker(song_groups=choices.song_groups)
        self.dates = QCheckBox("Different dates")
        self.dates.setObjectName("different_dates")
        sources = TitledSection(title="Sources")
        sources.add(widget=self.source)
        sources.add(widget=self.dates)
        song = TitledSection(title="Song")
        song.add(widget=self.song, stretch=1)
        self.shape = ShapeChoice(landscape_name="landscape", portrait_name="portrait")
        orientation = TitledSection(title="Orientation")
        orientation.add(widget=self.shape)
        self.photos = PhotoFillControls(choose_folder=choose_photo_folder, preferences=preferences)
        photos = TitledSection(title="Photos")
        photos.add(widget=self.photos, stretch=1)
        initial_output = preferences.music_output_folder(default=output_folder)
        save_output = lambda folder: preferences.save_music_output_folder(folder=folder)
        self.output = OutputFolderPicker(
            initial_folder=initial_output, input_name="output_folder",
            button_name="choose_output_folder", choose_folder=choose_output_folder,
            on_changed=save_output,
        )
        output = TitledSection(title="Output")
        output.add(widget=self.output)
        splitter = SectionSplitter(object_name="music_sections")
        splitter.add(widget=sources)
        splitter.add(widget=song, stretch=1)
        splitter.add(widget=orientation)
        splitter.add(widget=photos)
        splitter.add(widget=output)
        hints = []
        for section in (sources, song, orientation, photos, output):
            hint = section.sizeHint()
            height = hint.height()
            hints.append(height)
        splitter.setSizes(hints)
        self.splitter = splitter
