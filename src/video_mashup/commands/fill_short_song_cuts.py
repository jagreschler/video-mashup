import random

from video_mashup.queries.find_photos import FindPhotos
from video_mashup.queries.insert_photo_shots import InsertPhotoShots
from video_mashup.queries.pick_photos import PickPhotos
from video_mashup.value_objects.mashup_shot import MashupShot


class FillShortSongCuts:
    def call(
        self, *, shots: tuple[MashupShot, ...], durations: tuple[float, ...], photo_folders: tuple[str, ...],
        photo_under: float, rng: random.Random | None,
    ) -> tuple[MashupShot, ...]:
        short_count = 0
        for duration in durations:
            if duration + 0.0005 < photo_under:
                short_count = short_count + 1
        if short_count == 0:
            return shots
        finder = FindPhotos()
        photos = finder.call(folders=photo_folders)
        picker = PickPhotos()
        chosen_rng = rng
        if chosen_rng is None:
            chosen_rng = random.Random()
        picked = picker.call(photos=photos, count=short_count, rng=chosen_rng)
        inserter = InsertPhotoShots()
        return inserter.call(shots=shots, durations=durations, photo_under=photo_under, photos=picked)
