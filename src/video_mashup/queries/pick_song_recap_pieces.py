from video_mashup.queries.trim_song_recap_pieces import TrimSongRecapPieces
from video_mashup.value_objects.recap_piece import RecapPiece


class PickSongRecapPieces:
    def call(self, *, pieces: tuple[RecapPiece, ...], target: float) -> tuple[RecapPiece, ...]:
        count = 1
        chosen = self._spaced(pieces=pieces, count=count)
        while self._covered(pieces=chosen) + 0.0005 < target and count < len(pieces):
            count = count + 1
            chosen = self._spaced(pieces=pieces, count=count)
        trimmer = TrimSongRecapPieces()
        return trimmer.call(pieces=chosen, target=target)

    def _spaced(self, *, pieces: tuple[RecapPiece, ...], count: int) -> tuple[RecapPiece, ...]:
        indexes = []
        last = len(pieces) - 1
        for slot in range(count):
            index = 0
            if count > 1:
                index = int(round(slot * last / (count - 1)))
            if len(indexes) > 0 and index <= indexes[-1]:
                index = indexes[-1] + 1
            if index > last:
                break
            indexes.append(index)
        indexes = self._switch_videos(pieces=pieces, indexes=indexes)
        chosen = []
        for index in indexes:
            chosen.append(pieces[index])
        return tuple(chosen)

    def _switch_videos(self, *, pieces: tuple[RecapPiece, ...], indexes: list[int]) -> list[int]:
        chosen = list(indexes)
        for slot in range(1, len(chosen)):
            previous = pieces[chosen[slot - 1]]
            current = pieces[chosen[slot]]
            if current.video_path != previous.video_path:
                continue
            limit = len(pieces)
            if slot + 1 < len(chosen):
                limit = chosen[slot + 1]
            replacement = self._other_video(
                pieces=pieces, start=chosen[slot] + 1, stop=limit, video_path=previous.video_path,
            )
            if replacement is None:
                replacement = self._other_video(
                    pieces=pieces, start=chosen[slot - 1] + 1, stop=chosen[slot], video_path=previous.video_path,
                )
            if replacement is not None:
                chosen[slot] = replacement
        return chosen

    def _other_video(self, *, pieces, start: int, stop: int, video_path: str) -> int | None:
        for index in range(start, stop):
            if pieces[index].video_path != video_path:
                return index
        return None

    def _covered(self, *, pieces: tuple[RecapPiece, ...]) -> float:
        total = 0.0
        for piece in pieces:
            length = piece.duration_seconds
            if length > 1.0:
                length = 1.0
            total = total + length
        return total
