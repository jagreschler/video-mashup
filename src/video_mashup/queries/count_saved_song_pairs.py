from video_mashup.queries.read_project_file import ReadProjectFile
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.value_objects.song_history_counts import SongHistoryCounts


class CountSavedSongPairs:
    def call(self, *, db_path: str) -> SongHistoryCounts:
        history = MashupHistory(path=db_path)
        saved = history.list_all()
        seen = set()
        pair_counts = {}
        opening_counts = {}
        reader = ReadProjectFile()
        for row in saved:
            if row.project_path in seen:
                continue
            seen.add(row.project_path)
            shots = self._shots(reader=reader, path=row.project_path)
            if shots is None:
                continue
            self._count(shots=shots, pair_counts=pair_counts, opening_counts=opening_counts)
        return SongHistoryCounts(
            pair_counts=tuple(pair_counts.items()), opening_counts=tuple(opening_counts.items()),
        )

    def _shots(self, *, reader, path: str):
        try:
            return reader.call(path=path)
        except RuntimeError:
            return None

    def _count(self, *, shots, pair_counts, opening_counts) -> None:
        song_shots = []
        for shot in shots:
            if shot.recap is True:
                continue
            song_shots.append(shot)
        if len(song_shots) == 0:
            return
        opening = song_shots[0].video_path
        opening_counts[opening] = opening_counts.get(opening, 0) + 1
        index = 0
        while index + 1 < len(song_shots):
            key = self._pair_key(path_a=song_shots[index].video_path, path_b=song_shots[index + 1].video_path)
            pair_counts[key] = pair_counts.get(key, 0) + 1
            index = index + 1

    def _pair_key(self, *, path_a: str, path_b: str) -> tuple[str, str]:
        if path_a < path_b:
            return (path_a, path_b)
        return (path_b, path_a)
