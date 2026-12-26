import sys

from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.queries.list_song_templates import ListSongTemplates


class TemplatesSubcommand:
    def call(self, *, song_name: str | None, db_path: str | None) -> None:
        chosen_db = db_path
        if chosen_db is None:
            default_db = DefaultDbPath()
            chosen_db = default_db.call()
        list_song_templates_query = ListSongTemplates()
        try:
            templates = list_song_templates_query.call(db_path=chosen_db, song_name=song_name)
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        if len(templates) == 0:
            print("No song templates found.")
            return
        for template in templates:
            print(template.name)
