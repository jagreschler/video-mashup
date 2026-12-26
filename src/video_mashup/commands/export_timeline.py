from pathlib import Path

from video_mashup.commands.probe_video_metadata import ProbeVideoMetadata
from video_mashup.commands.write_timeline_xml import WriteTimelineXml
from video_mashup.presenters.render_fcp_xml import RenderFcpXml
from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.queries.find_song_export_segments import FindSongExportSegments
from video_mashup.queries.read_project_file import ReadProjectFile
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.export_result import ExportResult
from video_mashup.value_objects.project_shot import ProjectShot


class ExportTimeline:
    def call(
        self,
        *,
        project_path: str,
        output_path: str,
        fps: int,
        name: str,
        db_path: str | None = None,
        audio_path: str | None = None,
    ) -> ExportResult:
        reader = ReadProjectFile()
        shots = reader.call(path=project_path)
        chosen_audio = self._audio(reader=reader, project_path=project_path, db_path=db_path, audio_path=audio_path)
        probe = ProbeVideoMetadata()
        metadata = probe.call(shots=shots, sequence_fps=fps)
        renderer = RenderFcpXml()
        audio_frames = self._audio_frames(shots=shots, fps=fps)
        audio_segments = ()
        if chosen_audio is not None:
            song_name = reader.song_name(path=project_path)
            finder = FindSongExportSegments()
            max_seconds = audio_frames / fps
            audio_segments = finder.call(db_path=db_path, song_name=song_name, max_seconds=max_seconds)
        xml = renderer.call(
            shots=shots, metadata=metadata, fps=fps, name=name, audio_path=chosen_audio,
            audio_frames=audio_frames, audio_segments=audio_segments,
        )
        writer = WriteTimelineXml()
        writer.call(path=output_path, xml=xml)
        if db_path is not None:
            history = MashupHistory(path=db_path)
            project = str(Path(project_path).expanduser().resolve())
            xml_path = str(Path(output_path).expanduser().resolve())
            history.update_xml(project_path=project, xml_path=xml_path)
        total_seconds = 0.0
        for shot in shots:
            total_seconds = total_seconds + shot.duration_seconds
        return ExportResult(
            shot_count=len(shots),
            duration_seconds=round(total_seconds, 3),
            duration_frames=self._frames(shots=shots, fps=fps),
            fps=fps,
            output_path=output_path,
        )

    def _audio(
        self, *, reader: ReadProjectFile, project_path: str, db_path: str | None, audio_path: str | None,
    ) -> str | None:
        if audio_path is not None:
            audio_file = Path(audio_path).expanduser()
            if audio_file.is_file() is False:
                raise ValueError(f"Audio file not found: {audio_path}")
            resolved = audio_file.resolve()
            return str(resolved)
        song_name = reader.song_name(path=project_path)
        if song_name is None:
            return None
        if db_path is None:
            raise ValueError(f"Song not found: {song_name}")
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Song not found: {song_name}")
        if song.audio_path is not None:
            return song.audio_path
        audio_library = AudioLibrary(path=db_path)
        finder = FindAudioForSong()
        matched = finder.call(library=audio_library, song_name=song.name)
        if matched is not None:
            return matched.path
        return song.source_path

    def _frames(self, *, shots: tuple[ProjectShot, ...], fps: int) -> int:
        cursor = 0
        for shot in shots:
            in_frame = int(round(shot.in_seconds * fps))
            out_frame = int(round(shot.out_seconds * fps))
            if out_frame <= in_frame:
                out_frame = in_frame + 1
            cursor = cursor + (out_frame - in_frame)
        return cursor

    def _audio_frames(self, *, shots: tuple[ProjectShot, ...], fps: int) -> int:
        song_shots = []
        for shot in shots:
            if shot.recap is True:
                break
            song_shots.append(shot)
        return self._frames(shots=tuple(song_shots), fps=fps)
