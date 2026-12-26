import xml.etree.ElementTree as ET

from video_mashup.presenters.append_sliced_audio_track import AppendSlicedAudioTrack
from video_mashup.value_objects.song_segment import SongSegment


class AppendSongAudioTracks:
    def call(
        self, *, audio: ET.Element, segments: tuple[SongSegment, ...], audio_path: str,
        fps: int, total_frames: int, first_track_index: int = 1,
    ) -> None:
        quiet_segments, song_segments = self._split(segments=segments)
        writer = AppendSlicedAudioTrack()
        file_defined: dict[str, bool] = {}
        if len(quiet_segments) > 0:
            writer.call(
                audio=audio, segments=quiet_segments, audio_path=audio_path, fps=fps,
                total_frames=total_frames, track_index=first_track_index, file_defined=file_defined,
            )
            if len(song_segments) > 0:
                writer.call(
                    audio=audio, segments=song_segments, audio_path=audio_path, fps=fps,
                    total_frames=total_frames, track_index=first_track_index + 1,
                    file_defined=file_defined,
                )
            return
        writer.call(
            audio=audio, segments=song_segments, audio_path=audio_path, fps=fps,
            total_frames=total_frames, track_index=first_track_index, file_defined=file_defined,
        )

    def _split(
        self, *, segments: tuple[SongSegment, ...],
    ) -> tuple[tuple[SongSegment, ...], tuple[SongSegment, ...]]:
        quiet = []
        song = []
        for segment in segments:
            if segment.speaking is True:
                quiet.append(segment)
            else:
                song.append(segment)
        return tuple(quiet), tuple(song)
