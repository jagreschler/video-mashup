import random

from video_mashup.errors.no_photos_found import NoPhotosFound


class PickPhotos:
    def call(self, *, photos: tuple[str, ...], count: int, rng: random.Random) -> tuple[str, ...]:
        if count <= 0:
            return ()
        if len(photos) == 0:
            raise NoPhotosFound()
        remaining = list(photos)
        rng.shuffle(remaining)
        picked: list[str] = []
        while len(picked) < count:
            if len(remaining) == 0:
                remaining = list(photos)
                rng.shuffle(remaining)
            chosen = remaining.pop()
            picked.append(chosen)
        return tuple(picked)
