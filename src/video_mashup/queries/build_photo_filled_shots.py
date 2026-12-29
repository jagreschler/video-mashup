import random

from video_mashup.queries.find_long_song_durations import FindLongSongDurations
from video_mashup.queries.find_photos import FindPhotos
from video_mashup.queries.insert_photo_shots import InsertPhotoShots
from video_mashup.queries.pick_photos import PickPhotos
from video_mashup.value_objects.mashup_shot import MashupShot


class BuildPhotoFilledShots:
    def call(
        self, *, shots: tuple[MashupShot, ...], recap_shots: tuple[MashupShot, ...],
        durations: tuple[float, ...], photo_folders: tuple[str, ...], photo_under: float,
        rng: random.Random | None,
    ) -> tuple[MashupShot, ...]:
        finder = FindLongSongDurations()
        long_durations = finder.call(durations=durations, photo_under=photo_under)
        short_count = len(durations) - len(long_durations)
        filled = shots
        if short_count > 0:
            filled = self._insert(
                shots=shots, durations=durations, photo_folders=photo_folders,
                photo_under=photo_under, rng=rng, short_count=short_count,
            )
        recap = self._reindex(shots=recap_shots, start=len(filled) + 1)
        return filled + recap

    def _insert(
        self, *, shots: tuple[MashupShot, ...], durations: tuple[float, ...],
        photo_folders: tuple[str, ...], photo_under: float, rng: random.Random | None, short_count: int,
    ) -> tuple[MashupShot, ...]:
        finder = FindPhotos()
        photos = finder.call(folders=photo_folders)
        picker = PickPhotos()
        chosen_rng = rng
        if chosen_rng is None:
            chosen_rng = random.Random()
        picked = picker.call(photos=photos, count=short_count, rng=chosen_rng)
        inserter = InsertPhotoShots()
        return inserter.call(shots=shots, durations=durations, photo_under=photo_under, photos=picked)

    def _reindex(self, *, shots: tuple[MashupShot, ...], start: int) -> tuple[MashupShot, ...]:
        rebuilt: list[MashupShot] = []
        index = start
        for shot in shots:
            rebuilt.append(
                MashupShot(
                    index=index, video_path=shot.video_path, in_seconds=shot.in_seconds,
                    out_seconds=shot.out_seconds, duration_seconds=shot.duration_seconds,
                    transition_out=shot.transition_out, recap=shot.recap,
                )
            )
            index = index + 1
        return tuple(rebuilt)
