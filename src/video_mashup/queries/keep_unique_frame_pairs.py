from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.song_clips_stay_in_order import SongClipsStayInOrder
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_shot_uses import SongShotUses


class KeepUniqueFramePairs:
    def call(self, *, picked, refined, settings):
        by_path = {}
        for video in settings.videos:
            by_path[video.path] = video
        times = self._times(picked=picked, settings=settings)
        shots = list(picked)
        order = SongClipsStayInOrder()
        for index in range(1, len(shots)):
            start = refined[index].in_seconds
            if self._room(shot=picked[index], start=start, by_path=by_path) is True:
                stays = order.call(shots=tuple(shots), index=index, start=start)
                if stays is True:
                    trial = self._moved(shots=tuple(shots), index=index, start=start)
                    if self._unique(shots=trial, times=times) is True:
                        shots = list(trial)
        return tuple(shots)

    def _times(self, *, picked, settings):
        reader = FindSongShotUses()
        first = picked[0]
        uses = reader.call(
            shots=picked, settings=settings,
            current_path=first.video_path, out_time=first.out_seconds,
        )
        return uses.times_by_path

    def _room(self, *, shot, start: float, by_path) -> bool:
        video = by_path.get(shot.video_path)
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

    def _unique(self, *, shots, times) -> bool:
        finder = FindNearestFrameTime()
        partners = {}
        uses = SongShotUses(
            source_time=None, partners=partners, uses={}, video_cuts={},
            earlier_by_path={}, times_by_path=times,
        )
        for shot, following in zip(shots, shots[1:]):
            left_times = times.get(shot.video_path)
            right_times = times.get(following.video_path)
            if left_times is None or right_times is None or len(left_times) == 0 or len(right_times) == 0:
                return False
            left = finder.call(times=left_times, moment=shot.out_seconds)
            right = finder.call(times=right_times, moment=following.in_seconds)
            allowed = uses.allows(
                path_a=shot.video_path, time_a=left, path_b=following.video_path, time_b=right,
            )
            if allowed is False:
                return False
            partners[(shot.video_path, left, following.video_path)] = right
            partners[(following.video_path, right, shot.video_path)] = left
        return True
