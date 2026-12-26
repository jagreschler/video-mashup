import sqlite3

from video_mashup.value_objects.song_segment import SongSegment


class SongTemplateCuts:
    def insert(
        self, *, connection: sqlite3.Connection, template_id: int, cuts: tuple[SongSegment, ...],
    ) -> None:
        position = 0
        for cut in cuts:
            quiet = 0
            if cut.speaking is True:
                quiet = 1
            start = round(cut.start_seconds, 3)
            end = round(cut.end_seconds, 3)
            connection.execute(
                "INSERT INTO song_cuts (song_template_id, position, start_seconds, end_seconds, quiet) VALUES (?, ?, ?, ?, ?)",
                (template_id, position, start, end, quiet),
            )
            position = position + 1

    def read(self, *, connection: sqlite3.Connection, template_id: int) -> tuple[SongSegment, ...]:
        query = "SELECT start_seconds, end_seconds, quiet FROM song_cuts WHERE song_template_id = ? ORDER BY position"
        rows = connection.execute(query, (template_id,)).fetchall()
        cuts = []
        for row in rows:
            speaking = bool(row["quiet"])
            cuts.append(SongSegment(start_seconds=row[0], end_seconds=row[1], speaking=speaking))
        return tuple(cuts)
