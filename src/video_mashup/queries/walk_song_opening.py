import json

from video_mashup.queries.find_song_cut_choices import FindSongCutChoices
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_walk_state import SongWalkState


class WalkSongOpening:
    backup_limit = 200

    def call(
        self, *, opening, videos, grouped, durations, max_distance, max_videos, embeddings, embedding_index,
        different_dates, same_name, min_similarity, refined_cuts, pairs, used_combos=(), used_edits=(), backup=True,
    ):
        self._allow_backup = backup
        state = SongWalkState(
            shots=(), used=(opening.path,), cursors=(), current=opening, current_in=0.0, previous_path=None,
        )
        trail = []
        backups = 0
        fallback = None
        shared = dict(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embeddings=embeddings, embedding_index=embedding_index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, pairs=pairs,
        )
        while True:
            step = len(state.shots)
            duration = durations[step]
            if state.current.duration - state.current_in + 0.0005 < duration:
                state, backups, done = self._backup(trail=trail, backups=backups)
                if done is True:
                    return fallback
                continue
            if step == len(durations) - 1:
                shot = self._shot(index=step + 1, video=state.current, in_seconds=state.current_in, duration=duration, transition=None)
                shots = state.shots + (shot,)
                if self._combo_key(shots=shots) not in used_combos:
                    return shots
                fallback = self._keep(shots=shots, fallback=fallback, used_edits=used_edits)
                state, backups, done = self._backup(trail=trail, backups=backups)
                if done is True:
                    return fallback
                continue
            if len(trail) == step:
                choices = self._choices(state=state, shared=shared, needed=durations[step + 1], stage="saved")
                trail.append([state, list(choices), 0, "saved"])
            frame = trail[step]
            if frame[2] >= len(frame[1]) and self._more(frame=frame, state=state, shared=shared, needed=durations[step + 1]) is False:
                trail.pop()
                state, backups, done = self._backup(trail=trail, backups=backups)
                if done is True:
                    return fallback
                continue
            if frame[2] >= len(frame[1]):
                continue
            choice = frame[1][frame[2]]
            frame[2] = frame[2] + 1
            advanced = self._advance(
                state=state, choice=choice, duration=duration, step=step, refined_cuts=refined_cuts, needed=durations[step + 1],
            )
            if advanced is None:
                continue
            state = advanced

    def _more(self, *, frame, state, shared, needed) -> bool:
        if frame[3] == "relax":
            return False
        stage = "relax" if frame[3] == "live" else "live"
        found = self._choices(state=state, shared=shared, needed=needed, stage=stage)
        frame[3] = stage
        for choice in found:
            frame[1].append(choice)
        return True

    def _choices(self, *, state, shared, needed, stage):
        finder = FindSongCutChoices()
        used = set(state.used)
        cursors = dict(state.cursors)
        durations = shared["durations"]
        return finder.call(
            current=state.current, out_time=state.current_in + durations[len(state.shots)], videos=shared["videos"],
            grouped=shared["grouped"], embeddings=shared["embeddings"], max_distance=shared["max_distance"],
            min_similarity=shared["min_similarity"], different_dates=shared["different_dates"], same_name=shared["same_name"],
            used=used, max_videos=shared["max_videos"], needed=needed, cursors=cursors, index=shared["embedding_index"],
            pairs=shared["pairs"], previous_path=state.previous_path, stage=stage,
        )

    def _advance(self, *, state, choice, duration, step, refined_cuts, needed):
        to_seconds = choice.to_seconds
        cached = None
        if refined_cuts is not None:
            found = refined_cuts.get((state.current.path, choice.video.path, round(state.current_in + duration, 3), round(to_seconds, 3)))
            if found is not None:
                cached = found.refined_in
            else:
                reverse = refined_cuts.get((choice.video.path, state.current.path, round(to_seconds, 3), round(state.current_in + duration, 3)))
                if reverse is not None:
                    cached = reverse.refined_out
        cursors = dict(state.cursors)
        floor = cursors.get(choice.video.path, 0.0)
        if cached is not None and cached + 0.0005 >= floor and choice.video.duration - cached + 0.0005 >= needed:
            to_seconds = cached
        if to_seconds + 0.0005 < floor:
            return None
        transition = ShotTransition(
            type="match", distance=choice.distance, from_seconds=state.current_in + duration, to_seconds=to_seconds,
        )
        shot = self._shot(index=step + 1, video=state.current, in_seconds=state.current_in, duration=duration, transition=transition)
        cursors[state.current.path] = shot.out_seconds
        used = list(state.used)
        if choice.video.path not in used:
            used.append(choice.video.path)
        return SongWalkState(
            shots=state.shots + (shot,), used=tuple(used), cursors=tuple(cursors.items()), current=choice.video,
            current_in=to_seconds, previous_path=state.current.path,
        )

    def _keep(self, *, shots, fallback, used_edits):
        if fallback is None or (self._edit_key(shots=fallback) in used_edits and self._edit_key(shots=shots) not in used_edits):
            return shots
        return fallback

    def _edit_key(self, *, shots) -> tuple:
        edit = []
        for shot in shots:
            edit.append((shot.video_path, shot.in_seconds))
        return tuple(edit)

    def _backup(self, *, trail, backups):
        backups = backups + 1
        if self._allow_backup is False or backups > self.backup_limit or len(trail) == 0:
            return None, backups, True
        return trail[-1][0], backups, False

    def _combo_key(self, *, shots) -> str:
        paths = set()
        for shot in shots:
            paths.add(shot.video_path)
        return json.dumps(sorted(paths))

    def _shot(self, *, index: int, video, in_seconds: float, duration: float, transition):
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3),
            duration_seconds=rounded_duration, transition_out=transition,
        )
