from pathlib import Path

from video_mashup.commands.probe_video_metadata import ProbeVideoMetadata
from video_mashup.commands.write_timeline_xml import WriteTimelineXml
from video_mashup.presenters.render_song_review_xml import RenderSongReviewXml
from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.export_result import ExportResult
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.saved_song_template import SavedSongTemplate
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.video_metadata import VideoMetadata


class ExportSongReviewXml:
    def call(
        self, *, song_name: str, output_path: str, db_path: str, fps: int = 30,
        template_name: str | None = None, metadata_probe=None,
    ) -> ExportResult:
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Song not found: {song_name}")
        song_id = library.find_id(name=song_name)
        if song_id is None:
            raise ValueError(f"Song not found: {song_name}")
        self._check_source(song=song)
        store = SongTemplateStore(path=db_path)
        template = self._template(
            store=store, song_id=song_id, song_name=song_name, template_name=template_name,
        )
        audio_path = self._audio_path(song=song, db_path=db_path)
        metadata = self._metadata(
            path=song.source_path, fps=fps, fallback=template.duration_seconds, metadata_probe=metadata_probe,
        )
        renderer = RenderSongReviewXml()
        xml = renderer.call(
            name=song.name, video_path=song.source_path, audio_path=audio_path,
            video_metadata=metadata, segments=template.cuts, fps=fps,
        )
        writer = WriteTimelineXml()
        writer.call(path=output_path, xml=xml)
        frames = self._duration_frames(template=template, metadata=metadata, fps=fps)
        seconds = frames / fps
        return ExportResult(
            shot_count=len(template.cuts), duration_seconds=round(seconds, 3),
            duration_frames=frames, fps=fps, output_path=output_path,
        )

    def _check_source(self, *, song: SongCuts) -> None:
        if song.source_path == "":
            raise ValueError(f"Song has no source video: {song.name}")
        source = Path(song.source_path).expanduser()
        if source.is_file() is False:
            raise ValueError(f"Source video not found: {song.source_path}")

    def _template(
        self, *, store: SongTemplateStore, song_id: int, song_name: str, template_name: str | None,
    ) -> SavedSongTemplate:
        if template_name is not None:
            found = store.find(name=template_name)
            if found is None:
                raise ValueError(f"Song has no saved cuts: {song_name}")
            if found.song_id != song_id:
                raise ValueError(f"Song has no saved cuts: {song_name}")
            template = found
        else:
            templates = store.list_for_song(song_id=song_id)
            if len(templates) == 0:
                raise ValueError(f"Song has no saved cuts: {song_name}")
            template = templates[0]
        if len(template.cuts) == 0:
            raise ValueError(f"Song has no saved cuts: {song_name}")
        return template

    def _audio_path(self, *, song: SongCuts, db_path: str) -> str:
        if song.audio_path is not None and song.audio_path != "":
            return song.audio_path
        audio_library = AudioLibrary(path=db_path)
        finder = FindAudioForSong()
        matched = finder.call(library=audio_library, song_name=song.name)
        if matched is not None:
            return matched.path
        return song.source_path

    def _metadata(
        self, *, path: str, fps: int, fallback: float, metadata_probe,
    ) -> VideoMetadata:
        if metadata_probe is not None:
            probed = metadata_probe.call(path=path, sequence_fps=fps)
            return probed
        shot = ProjectShot(video_path=path, in_seconds=0.0, out_seconds=fallback, duration_seconds=fallback)
        probe = ProbeVideoMetadata()
        found = probe.call(shots=(shot,), sequence_fps=fps)
        return found[path]

    def _duration_frames(self, *, template: SavedSongTemplate, metadata: VideoMetadata, fps: int) -> int:
        video_frames = int(round(metadata.duration_seconds * fps))
        last_end = 0
        for cut in template.cuts:
            end = int(round(cut.end_seconds * fps))
            if end > last_end:
                last_end = end
        frames = video_frames
        if last_end > frames:
            frames = last_end
        if frames <= 0:
            return 1
        return frames
