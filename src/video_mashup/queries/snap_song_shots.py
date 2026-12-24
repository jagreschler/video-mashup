from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class SnapSongShots:
    def call(self, *, shots, durations, videos):
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        snapped = []
        for step, shot in enumerate(shots):
            duration = durations[step]
            video = by_path.get(shot.video_path)
            in_seconds = shot.in_seconds
            if video is not None:
                limit = 0.0
                if video.duration - duration > 0.0:
                    limit = video.duration - duration
                if in_seconds > limit:
                    in_seconds = limit
                if in_seconds < 0.0:
                    in_seconds = 0.0
            snapped.append(self._shot(shot=shot, in_seconds=in_seconds, duration=duration))
        return self._cuts(shots=tuple(snapped))

    def _shot(self, *, shot, in_seconds: float, duration: float) -> MashupShot:
        rounded_in = round(in_seconds, 3)
        rounded_out = round(in_seconds + duration, 3)
        return MashupShot(
            index=shot.index, video_path=shot.video_path, in_seconds=rounded_in,
            out_seconds=rounded_out, duration_seconds=duration, transition_out=shot.transition_out,
        )

    def _cuts(self, *, shots):
        fixed = []
        for step, shot in enumerate(shots):
            transition = shot.transition_out
            if transition is not None:
                following = shots[step + 1]
                transition = ShotTransition(
                    type=transition.type, distance=transition.distance,
                    from_seconds=shot.out_seconds, to_seconds=following.in_seconds,
                )
            fixed.append(
                MashupShot(
                    index=shot.index, video_path=shot.video_path, in_seconds=shot.in_seconds,
                    out_seconds=shot.out_seconds, duration_seconds=shot.duration_seconds,
                    transition_out=transition,
                )
            )
        return tuple(fixed)
