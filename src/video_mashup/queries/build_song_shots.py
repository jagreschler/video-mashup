import json

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.find_song_fresh_choice import FindSongFreshChoice
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_search_settings import SongSearchSettings
from video_mashup.value_objects.stored_frame import StoredFrame


class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True,
        min_similarity: float = 0.65, embeddings=None, different_dates: bool = False, same_name: bool = False,
        cache=None, refined_cuts=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        settings = SongSearchSettings(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embedding_index=index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, refined_cuts=refined_cuts,
        )
        best, fallback = None, None
        openings = self._openings(videos=videos, first=durations[0])
        failed = 0
        for opening in openings:
            shots = self._walk(opening=opening, settings=settings)
            if shots is None:
                failed = failed + 1
                if failed >= 25:
                    break
                continue
            if fallback is None:
                fallback = shots
            if self._combo_key(shots=shots) in used_combos:
                continue
            best = shots
            break
        chosen = best if best is not None else fallback
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        coarse = chosen
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, cache=cache)
        return self._final(coarse=coarse, chosen=chosen, durations=durations, videos=videos, grouped=grouped)

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

    def _walk(self, *, opening, settings):
        shots, current, current_in, used = [], opening, 0.0, {opening.path}
        for step, duration in enumerate(settings.durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if step == len(settings.durations) - 1:
                shots.append(self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=None))
                break
            planned = tuple(shots)
            choice = self._choice(
                current=current, out_time=current_in + duration, settings=settings, used=used,
                needed=settings.durations[step + 1], shots=planned,
            )
            if choice is None:
                return None
            video_b = choice.video
            to_seconds = choice.to_seconds
            cached = self._cached(
                refined_cuts=settings.refined_cuts, path_a=current.path, path_b=video_b.path,
                time_a=current_in + duration, time_b=to_seconds,
            )
            if cached is not None and video_b.duration - cached + 0.0005 >= settings.durations[step + 1]:
                if self._same_frame(grouped=settings.grouped, video=video_b, left=to_seconds, right=cached) is True:
                    to_seconds = cached
            transition = ShotTransition(type="match", distance=choice.distance, from_seconds=current_in + duration, to_seconds=to_seconds)
            shots.append(self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=transition))
            used.add(video_b.path)
            current, current_in = video_b, to_seconds
        return tuple(shots)

    def _choice(self, *, current, out_time, settings, used, needed, shots):
        live = FindSongLiveChoice()
        choice = live.call(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )
        if choice is not None:
            return choice
        fresh = FindSongFreshChoice()
        return fresh.call(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )

    def _refine(self, *, shots, videos, durations, cache):
        refiner = RefineShotSequence()
        return refiner.call(shots=shots, videos=videos, min_shot=min(durations), max_shot=max(durations), target_length=sum(durations), cache=cache, keep_forward=False)

    def _final(self, *, coarse, chosen, durations, videos, grouped):
        snapper = SnapSongShots()
        snapped = snapper.call(shots=chosen, durations=durations, videos=videos)
        uses = FindSongShotUses()
        if uses.holds(shots=snapped, videos=videos, grouped=grouped) is True:
            return snapped
        return snapper.call(shots=coarse, durations=durations, videos=videos)

    def _same_frame(self, *, grouped, video, left: float, right: float) -> bool:
        times = []
        for frame in grouped.get(video.id, []):
            times.append(frame.time)
        uses = FindSongShotUses()
        if len(times) == 0:
            return False
        return uses.nearest(times=tuple(times), moment=left) == uses.nearest(times=tuple(times), moment=right)

    def _cached(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found.refined_in
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        if reverse is None:
            return None
        return reverse.refined_out

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration, transition_out=transition)
