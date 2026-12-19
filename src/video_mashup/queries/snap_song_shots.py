from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class SnapSongShots:
    def call(self, *, shots, durations, videos):
        by_path = {video.path: video for video in videos}
        snapped, cursors = [], {}
        for step, shot in enumerate(shots):
            duration, video, in_seconds = durations[step], by_path.get(shot.video_path), shot.in_seconds
            floor = cursors.get(shot.video_path, 0.0)
            if in_seconds < floor:
                in_seconds = floor
            if video is not None:
                limit = video.duration - duration if video.duration - duration > 0.0 else 0.0
                if in_seconds > limit and floor <= limit:
                    in_seconds = limit
                if in_seconds < 0.0:
                    in_seconds = 0.0
            cursors[shot.video_path] = in_seconds + duration
            transition = shot.transition_out
            if transition is not None:
                transition = ShotTransition(
                    type=transition.type, distance=transition.distance,
                    from_seconds=round(in_seconds + duration, 3), to_seconds=transition.to_seconds,
                )
            snapped.append(
                MashupShot(
                    index=shot.index, video_path=shot.video_path, in_seconds=round(in_seconds, 3),
                    out_seconds=round(in_seconds + duration, 3), duration_seconds=duration, transition_out=transition,
                )
            )
        return tuple(snapped)
