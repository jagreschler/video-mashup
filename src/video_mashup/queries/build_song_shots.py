import json

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.find_song_fresh_choice import FindSongFreshChoice
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.keep_song_saved_cut import KeepSongSavedCut
from video_mashup.queries.keep_unique_frame_pairs import KeepUniqueFramePairs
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
        cache=None, refined_cuts=None, pair_uses=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        saved_counts = pair_uses
        if saved_counts is None:
            saved_counts = {}
        settings = SongSearchSettings(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embedding_index=index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, refined_cuts=refined_cuts, pair_uses=saved_counts,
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
        return self._finish(chosen=chosen, settings=settings, cache=cache, refine=refine)

    def _finish(self, *, chosen, settings, cache, refine: bool):
        snapper = SnapSongShots()
        picked = snapper.call(shots=chosen, durations=settings.durations, videos=settings.videos)
        if refine is False:
            return picked
        refined = self._refine(
            shots=chosen, videos=settings.videos, durations=settings.durations, cache=cache,
        )
        snapped = snapper.call(shots=refined, durations=settings.durations, videos=settings.videos)
        keeper = KeepUniqueFramePairs()
        return keeper.call(picked=picked, refined=snapped, settings=settings)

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
            keeper = KeepSongSavedCut()
            to_seconds = keeper.call(
                settings=settings, shots=planned, current=current, out_time=current_in + duration,
                video_b=video_b, picked_time=choice.to_seconds, needed=settings.durations[step + 1],
            )
            transition = ShotTransition(
                type="match", distance=choice.distance, from_seconds=current_in + duration, to_seconds=to_seconds,
            )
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
        shortest = min(durations)
        longest = max(durations)
        total = sum(durations)
        refiner = RefineShotSequence()
        return refiner.call(
            shots=shots, videos=videos, min_shot=shortest, max_shot=longest, target_length=total, cache=cache,
            keep_forward=False,
        )

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in,
            out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration,
            transition_out=transition,
        )
