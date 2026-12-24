from video_mashup.queries.find_song_fresh_choices import FindSongFreshChoices
from video_mashup.queries.find_song_live_choices import FindSongLiveChoices
from video_mashup.queries.find_song_saved_choices import FindSongSavedChoices
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_walk_frame import SongWalkFrame
from video_mashup.value_objects.song_walk_state import SongWalkState


class WalkSongOpening:
    backup_limit = 200

    def call(self, *, opening, settings):
        state = SongWalkState(shots=(), used=(opening.path,), cursors=(), current=opening, current_in=0.0)
        pair_counts = dict(settings.pair_counts)
        trail = []
        backups = 0
        while True:
            step = len(state.shots)
            duration = settings.durations[step]
            if state.current.duration - state.current_in + 0.0005 < duration:
                state, pair_counts, backups, done = self._backup(trail=trail, backups=backups)
                if done is True:
                    return None
                continue
            if step == len(settings.durations) - 1:
                shot = self._shot(index=step + 1, video=state.current, in_seconds=state.current_in, duration=duration, transition=None)
                return state.shots + (shot,)
            if len(trail) == step:
                choices = self._saved_choices(state=state, settings=settings, needed=settings.durations[step + 1], pair_counts=pair_counts)
                frame = SongWalkFrame(state=state, choices=list(choices), next_index=0, loaded_live=False, loaded_fresh=False, pair_counts=dict(pair_counts))
                trail.append(frame)
            frame = trail[step]
            if frame.next_index >= len(frame.choices) and self._load_more(frame=frame, state=state, settings=settings, needed=settings.durations[step + 1]) is False:
                trail.pop()
                state, pair_counts, backups, done = self._backup(trail=trail, backups=backups)
                if done is True:
                    return None
                continue
            if frame.next_index >= len(frame.choices):
                continue
            choice = frame.choices[frame.next_index]
            frame.next_index = frame.next_index + 1
            advanced = self._advance(
                state=state, choice=choice, duration=duration, step=step, settings=settings,
                needed=settings.durations[step + 1], pair_counts=pair_counts,
            )
            if advanced is None:
                continue
            state = advanced

    def _load_more(self, *, frame, state, settings, needed) -> bool:
        if frame.loaded_fresh is True:
            return False
        if frame.loaded_live is False:
            frame.loaded_live = True
            found = self._live_choices(state=state, settings=settings, needed=needed, pair_counts=frame.pair_counts)
        else:
            frame.loaded_fresh = True
            found = self._fresh_choices(state=state, settings=settings, needed=needed, pair_counts=frame.pair_counts)
        for choice in found:
            frame.choices.append(choice)
        return True

    def _saved_choices(self, *, state, settings, needed, pair_counts):
        finder = FindSongSavedChoices()
        return finder.call(
            current=state.current, out_time=state.current_in + settings.durations[len(state.shots)],
            settings=settings, used=set(state.used), cursors=dict(state.cursors), needed=needed, pair_counts=pair_counts,
        )

    def _live_choices(self, *, state, settings, needed, pair_counts):
        finder = FindSongLiveChoices()
        return finder.call(
            current=state.current, out_time=state.current_in + settings.durations[len(state.shots)],
            settings=settings, used=set(state.used), cursors=dict(state.cursors), needed=needed, pair_counts=pair_counts,
        )

    def _fresh_choices(self, *, state, settings, needed, pair_counts):
        finder = FindSongFreshChoices()
        return finder.call(
            current=state.current, out_time=state.current_in + settings.durations[len(state.shots)],
            settings=settings, used=set(state.used), cursors=dict(state.cursors), needed=needed, pair_counts=pair_counts,
        )

    def _advance(self, *, state, choice, duration, step, settings, needed, pair_counts):
        to_seconds = choice.to_seconds
        cached = self._cached(
            settings=settings, path_a=state.current.path, path_b=choice.video.path,
            time_a=state.current_in + duration, time_b=to_seconds,
        )
        cursors = dict(state.cursors)
        floor = cursors.get(choice.video.path, 0.0)
        if cached is not None and cached + 0.0005 >= floor and choice.video.duration - cached + 0.0005 >= needed:
            to_seconds = cached
        if to_seconds + 0.0005 < floor:
            return None
        transition = ShotTransition(
            type="match", distance=choice.distance, from_seconds=state.current_in + duration, to_seconds=to_seconds,
        )
        shot = self._shot(
            index=step + 1, video=state.current, in_seconds=state.current_in, duration=duration, transition=transition,
        )
        cursors[state.current.path] = shot.out_seconds
        used = list(state.used)
        if choice.video.path not in used:
            used.append(choice.video.path)
        key = self._pair_key(path_a=state.current.path, path_b=choice.video.path)
        pair_counts[key] = pair_counts.get(key, 0) + 1
        return SongWalkState(
            shots=state.shots + (shot,), used=tuple(used), cursors=tuple(cursors.items()), current=choice.video,
            current_in=to_seconds,
        )

    def _pair_key(self, *, path_a: str, path_b: str) -> tuple[str, str]:
        if path_a < path_b:
            return (path_a, path_b)
        return (path_b, path_a)

    def _cached(self, *, settings, path_a: str, path_b: str, time_a: float, time_b: float):
        refined_cuts = settings.refined_cuts
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found.refined_in
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        if reverse is None:
            return None
        return reverse.refined_out

    def _backup(self, *, trail, backups):
        backups = backups + 1
        if backups > self.backup_limit or len(trail) == 0:
            return None, {}, backups, True
        frame = trail[-1]
        return frame.state, dict(frame.pair_counts), backups, False

    def _shot(self, *, index: int, video, in_seconds: float, duration: float, transition):
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3),
            duration_seconds=rounded_duration, transition_out=transition,
        )
