import sys

from video_mashup.commands.replace_song_master_template import ReplaceSongMasterTemplate
from video_mashup.queries.default_db_path import DefaultDbPath


class ReplaceTemplateSubcommand:
    def call(
        self, *, song_name: str, xml_path: str, db_path: str | None, quiet_track: int | None,
        song_tracks: str, audio_path: str | None,
    ) -> None:
        chosen_db = db_path
        if chosen_db is None:
            default_db = DefaultDbPath()
            chosen_db = default_db.call()
        replace_template_command = ReplaceSongMasterTemplate()
        try:
            tracks = self._song_tracks(text=song_tracks)
            song = replace_template_command.call(
                song_name=song_name, xml_path=xml_path, db_path=chosen_db,
                quiet_track=quiet_track, song_tracks=tracks, audio_path=audio_path,
            )
        except (RuntimeError, OSError, ValueError, FileNotFoundError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        print(f"Replaced master template for {song.name} ({len(song.cuts)} cuts).")

    def _song_tracks(self, *, text: str) -> tuple[int, ...]:
        parts = text.split(",")
        numbers = []
        for part in parts:
            stripped = part.strip()
            if stripped == "":
                continue
            numbers.append(int(stripped))
        return tuple(numbers)
