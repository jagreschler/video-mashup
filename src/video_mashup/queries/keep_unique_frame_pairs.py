from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class KeepUniqueFramePairs:
    def call(self, *, picked, refined, videos, grouped):
        shots = list(picked)
        index = 1
        while index < len(shots):
            start = refined[index].in_seconds
            if self._room(shot=picked[index], start=start, videos=videos) is True:
                trial = self._moved(shots=tuple(shots), index=index, start=start)
                if self._unique(shots=trial, videos=videos, grouped=grouped) is True:
                    shots = list(trial)
            index = index + 1
        return tuple(shots)

    def _room(self, *, shot, start: float, videos) -> bool:
        video = None
        for item in videos:
            if item.path == shot.video_path:
                video = item
        if video is None:
            return False
        if start < 0.0:
            return False
        if start + shot.duration_seconds > video.duration + 0.0005:
            return False
        return True

    def _moved(self, *, shots, index: int, start: float):
        updated = list(shots)
        current = shots[index]
        stop = round(start + current.duration_seconds, 3)
        transition = current.transition_out
        if transition is not None:
            transition = ShotTransition(
                type=transition.type, distance=transition.distance,
                from_seconds=stop, to_seconds=transition.to_seconds,
            )
        updated[index] = MashupShot(
            index=current.index, video_path=current.video_path, in_seconds=round(start, 3),
            out_seconds=stop, duration_seconds=current.duration_seconds, transition_out=transition,
        )
        previous = shots[index - 1]
        prior = previous.transition_out
        if prior is not None:
            prior = ShotTransition(
                type=prior.type, distance=prior.distance,
                from_seconds=previous.out_seconds, to_seconds=round(start, 3),
            )
        updated[index - 1] = MashupShot(
            index=previous.index, video_path=previous.video_path, in_seconds=previous.in_seconds,
            out_seconds=previous.out_seconds, duration_seconds=previous.duration_seconds, transition_out=prior,
        )
        return tuple(updated)

    def _unique(self, *, shots, videos, grouped) -> bool:
        reader = FindSongShotUses()
        finder = FindNearestFrameTime()
        times = self._times(videos=videos, grouped=grouped)
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            prior = shots[:index]
            uses = reader.call(
                shots=prior, videos=videos, grouped=grouped,
                current_path=shot.video_path, out_time=shot.out_seconds,
            )
            left = finder.call(times=times[shot.video_path], moment=shot.out_seconds)
            right = finder.call(times=times[following.video_path], moment=following.in_seconds)
            held = uses.partner(path=shot.video_path, frame_time=left, other_path=following.video_path)
            if held is not None and held != right:
                return False
            if held is None and uses.taken(
                path=following.video_path, frame_time=right, other_path=shot.video_path, source_time=left,
            ) is True:
                return False
            index = index + 1
        return True

    def _times(self, *, videos, grouped):
        found = {}
        for video in videos:
            times = []
            for frame in grouped.get(video.id, []):
                times.append(frame.time)
            ordered = sorted(times)
            found[video.path] = tuple(ordered)
        return found
