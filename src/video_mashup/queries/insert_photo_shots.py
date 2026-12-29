from video_mashup.queries.is_short_cut import IsShortCut
from video_mashup.queries.is_still_image import IsStillImage
from video_mashup.value_objects.mashup_shot import MashupShot


class InsertPhotoShots:
    def call(
        self, *, shots: tuple[MashupShot, ...], durations: tuple[float, ...], photo_under: float,
        photos: tuple[str, ...],
    ) -> tuple[MashupShot, ...]:
        merged: list[MashupShot] = []
        checker = IsShortCut()
        video_index = 0
        photo_index = 0
        for duration in durations:
            short = checker.call(duration=duration, photo_under=photo_under)
            if short is True:
                photo_path = photos[photo_index]
                photo_index = photo_index + 1
                merged.append(self._photo(index=len(merged) + 1, path=photo_path, duration=duration))
                continue
            video_shot = shots[video_index]
            video_index = video_index + 1
            merged.append(self._video(shot=video_shot, index=len(merged) + 1))
        return self._clear_split_cuts(shots=tuple(merged))

    def _photo(self, *, index: int, path: str, duration: float) -> MashupShot:
        rounded = round(duration, 3)
        return MashupShot(
            index=index, video_path=path, in_seconds=0.0, out_seconds=rounded,
            duration_seconds=rounded, transition_out=None,
        )

    def _video(self, *, shot: MashupShot, index: int) -> MashupShot:
        return MashupShot(
            index=index, video_path=shot.video_path, in_seconds=shot.in_seconds, out_seconds=shot.out_seconds,
            duration_seconds=shot.duration_seconds, transition_out=shot.transition_out, recap=shot.recap,
        )

    def _clear_split_cuts(self, *, shots: tuple[MashupShot, ...]) -> tuple[MashupShot, ...]:
        checker = IsStillImage()
        cleared: list[MashupShot] = []
        last = len(shots) - 1
        for index, shot in enumerate(shots):
            transition = shot.transition_out
            if index < last:
                following = shots[index + 1]
                still = checker.call(path=following.video_path)
                if still is True:
                    transition = None
            cleared.append(
                MashupShot(
                    index=shot.index, video_path=shot.video_path, in_seconds=shot.in_seconds,
                    out_seconds=shot.out_seconds, duration_seconds=shot.duration_seconds,
                    transition_out=transition, recap=shot.recap,
                )
            )
        return tuple(cleared)
