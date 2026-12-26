import sys

from video_mashup.commands.export_song_review_xml import ExportSongReviewXml
from video_mashup.queries.default_db_path import DefaultDbPath


class ExportReviewSubcommand:
    def call(
        self, *, song_name: str, output_path: str, db_path: str | None, fps: int,
        template_name: str | None,
    ) -> None:
        if fps <= 0:
            print("--fps must be greater than 0", file=sys.stderr)
            raise SystemExit(1)
        chosen_db = db_path
        if chosen_db is None:
            default_db = DefaultDbPath()
            chosen_db = default_db.call()
        export_song_review_xml_command = ExportSongReviewXml()
        try:
            result = export_song_review_xml_command.call(
                song_name=song_name, output_path=output_path, db_path=chosen_db, fps=fps,
                template_name=template_name,
            )
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        print(f"{song_name}: {result.shot_count} cuts, saved {result.output_path}")
