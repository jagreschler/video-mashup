from video_mashup.value_objects.mashup_shot import MashupShot


class BuildSongRecapShots:
    def call(self, *, shots: tuple[MashupShot, ...], recap_length: float) -> tuple[MashupShot, ...]:
        available = 0.0
        for shot in shots:
            available = available + shot.duration_seconds
        if len(shots) == 0 or recap_length <= 0 or available <= 0:
            return ()
        target = recap_length
        if available < target:
            target = available
        count = 1
        if target > 1.0:
            count = int(target + 0.5)
        clips = self._clips(shots=shots, target=target, count=count, available=available)
        return self._shots(clips=clips, start_index=len(shots) + 1)

    def _clips(self, *, shots, target: float, count: int, available: float):
        clips = []
        used = {}
        previous_path = None
        previous_end = None
        after = 0.0
        length = round(target / count, 3)
        for index in range(count):
            clip_length = length
            if index == count - 1:
                spent = 0.0
                for clip in clips:
                    spent = spent + clip[3]
                clip_length = round(target - spent, 3)
            window_start = available * index / count
            window_end = available * (index + 1) / count
            clip = self._pick(
                shots=shots, window_start=window_start, window_end=window_end, clip_length=clip_length,
                used=used, previous_path=previous_path, previous_end=previous_end, after=after,
            )
            if clip is None:
                break
            clips.append(clip)
            path, start, end, duration, timeline_end = clip
            used.setdefault(path, []).append((start, end))
            previous_path = path
            previous_end = end
            after = timeline_end
        return clips

    def _pick(self, *, shots, window_start, window_end, clip_length, used, previous_path, previous_end, after):
        timeline = 0.0
        same_video = None
        later = None
        for shot in shots:
            shot_start = timeline
            shot_end = timeline + shot.duration_seconds
            timeline = shot_end
            if shot_end <= after + 0.0005:
                continue
            placed = self._place(
                shot=shot, shot_start=shot_start, window_start=window_start, clip_length=clip_length,
                used=used, previous_path=previous_path, previous_end=previous_end, after=after,
            )
            if placed is None:
                continue
            overlaps = shot_start < window_end and shot_end > window_start
            if overlaps is False:
                if later is None:
                    later = placed
                continue
            if previous_path is None or shot.video_path != previous_path:
                return placed
            if same_video is None:
                same_video = placed
        if same_video is not None:
            return same_video
        return later

    def _place(self, *, shot, shot_start, window_start, clip_length, used, previous_path, previous_end, after):
        start = shot.in_seconds
        if window_start > shot_start:
            start = shot.in_seconds + (window_start - shot_start)
        floor = shot.in_seconds
        if after > shot_start:
            floor = shot.in_seconds + (after - shot_start)
        if start < floor:
            start = floor
        if previous_path == shot.video_path and previous_end is not None:
            if start + 0.0005 >= previous_end and start <= previous_end + 0.0005:
                jumped = shot.out_seconds - clip_length
                if jumped > previous_end + 0.0005:
                    start = jumped
        start = self._clear(start=start, clip_length=clip_length, shot=shot, used=used, floor=floor)
        if start is None:
            return None
        length = clip_length
        if shot.out_seconds - start + 0.0005 < length:
            if shot.duration_seconds + 0.0005 < clip_length:
                length = round(shot.out_seconds - start, 3)
            else:
                return None
        if length <= 0:
            return None
        start = round(start, 3)
        end = round(start + length, 3)
        timeline_end = shot_start + (end - shot.in_seconds)
        return (shot.video_path, start, end, round(end - start, 3), timeline_end)

    def _clear(self, *, start, clip_length, shot, used, floor):
        ranges = used.get(shot.video_path, [])
        moved = True
        while moved is True:
            moved = False
            for used_start, used_end in ranges:
                overlaps = start < used_end and used_start < start + clip_length
                if overlaps is True:
                    start = used_end
                    moved = True
        if start < floor:
            return None
        if start + 0.0005 >= shot.out_seconds:
            return None
        return start

    def _shots(self, *, clips, start_index: int) -> tuple[MashupShot, ...]:
        shots = []
        index = start_index
        for path, start, end, length, _timeline_end in clips:
            shots.append(
                MashupShot(
                    index=index, video_path=path, in_seconds=start, out_seconds=end,
                    duration_seconds=length, transition_out=None, recap=True,
                )
            )
            index = index + 1
        return tuple(shots)
