import math

from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.recap_piece import RecapPiece


class BuildSongRecapPieces:
    def call(self, *, shots: tuple[MashupShot, ...], whole_song: bool) -> tuple[RecapPiece, ...]:
        pieces = []
        for shot in shots:
            count = self._count(duration=shot.duration_seconds, whole_song=whole_song)
            length = shot.duration_seconds / count
            for index in range(count):
                start = shot.in_seconds + (index * length)
                end = shot.in_seconds + ((index + 1) * length)
                if index == count - 1:
                    end = shot.out_seconds
                pieces.append(
                    RecapPiece(
                        video_path=shot.video_path, in_seconds=start, out_seconds=end,
                        duration_seconds=end - start, shot_index=shot.index,
                        shot_duration=shot.duration_seconds, shot_out=shot.out_seconds,
                    )
                )
        return tuple(pieces)

    def _count(self, *, duration: float, whole_song: bool) -> int:
        if duration <= 1.0:
            return 1
        if whole_song is True:
            return math.ceil(duration - 0.0000001)
        count = int(duration + 0.5)
        if count < 1:
            return 1
        return count
