import sys

from video_mashup.commands.delete_song_template import DeleteSongTemplate
from video_mashup.queries.default_db_path import DefaultDbPath


class DeleteTemplateSubcommand:
    def call(self, *, name: str, db_path: str | None) -> None:
        chosen_db = db_path
        if chosen_db is None:
            default_db = DefaultDbPath()
            chosen_db = default_db.call()
        delete_song_template_command = DeleteSongTemplate()
        try:
            deleted = delete_song_template_command.call(db_path=chosen_db, name=name)
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        if deleted is False:
            print(f"Template not found: {name}", file=sys.stderr)
            raise SystemExit(1)
        if deleted is True:
            print(f"Deleted song template: {name}.")
