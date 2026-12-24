from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_next_cut import FindSongNextCut
from video_mashup.queries.find_song_saved_videos import FindSongSavedVideos
from video_mashup.value_objects.song_cut_choice import SongCutChoice


class FindSongCutChoices:
    def call(
        self, *, current, out_time: float, videos, grouped, embeddings, max_distance: int, min_similarity: float,
        different_dates: bool, same_name: bool, used, max_videos: int, needed: float, cursors, index, pairs,
        previous_path, stage: str = "all",
    ) -> tuple[SongCutChoice, ...]:
        if index is None:
            builder = BuildEmbeddingIndex()
            raw = embeddings if embeddings is not None else {}
            index = builder.call(embeddings=raw)
        finder = FindSongNextCut()
        allowed = finder._allowed_videos(
            current=current, videos=videos, different_dates=different_dates, same_name=same_name,
            used=used, max_videos=max_videos,
        )
        if stage != "relax":
            return self._choices(
                current=current, out_time=out_time, allowed=allowed, grouped=grouped, max_distance=max_distance,
                min_similarity=min_similarity, needed=needed, cursors=cursors, index=index, pairs=pairs,
                previous_path=previous_path, finder=finder, stage=stage,
            )
        if len(used) < max_videos:
            return ()
        wider = finder._allowed_videos(
            current=current, videos=videos, different_dates=different_dates, same_name=same_name,
            used=used, max_videos=len(videos),
        )
        extra = []
        seen = set()
        for video in allowed:
            seen.add(video.path)
        fresh = []
        for video in wider:
            if video.path not in seen:
                fresh.append(video)
        relaxed = self._choices(
            current=current, out_time=out_time, allowed=tuple(fresh), grouped=grouped, max_distance=max_distance,
            min_similarity=min_similarity, needed=needed, cursors=cursors, index=index, pairs=pairs,
            previous_path=previous_path, finder=finder, stage="fresh",
        )
        return relaxed

    def _choices(self, *, current, out_time, allowed, grouped, max_distance, min_similarity, needed, cursors, index, pairs, previous_path, finder, stage):
        saved = FindSongSavedVideos()
        ranked = saved.call(
            current=current, videos=allowed, pairs=pairs, cursors=cursors, needed=needed, previous_path=previous_path,
        )
        choices = []
        saved_paths = set()
        if stage != "live":
            for video in ranked:
                saved_paths.add(video.path)
                choice = self._one(
                    finder=finder, current=current, out_time=out_time, video=video, index=index, grouped=grouped,
                    max_distance=max_distance, min_similarity=min_similarity, needed=needed, cursors=cursors,
                )
                if choice is not None:
                    choices.append(choice)
        if stage == "saved":
            return tuple(choices)
        if stage == "live" or stage == "fresh":
            for video in ranked:
                saved_paths.add(video.path)
        remaining = []
        for video in allowed:
            if video.path not in saved_paths:
                remaining.append(video)
        live = self._live(
            finder=finder, current=current, out_time=out_time, videos=tuple(remaining), index=index, grouped=grouped,
            max_distance=max_distance, min_similarity=min_similarity, needed=needed, cursors=cursors,
        )
        for choice in live:
            choices.append(choice)
        return tuple(choices)

    def _one(self, *, finder, current, out_time, video, index, grouped, max_distance, min_similarity, needed, cursors):
        found = finder._one_video(
            finder=FindSongEmbeddingCut(), current=current, out_time=out_time, video=video, index=index, grouped=grouped,
            max_distance=max_distance, min_similarity=min_similarity, needed=needed, cursors=cursors,
        )
        if found is None:
            return None
        return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])

    def _live(self, *, finder, current, out_time, videos, index, grouped, max_distance, min_similarity, needed, cursors):
        embedder = FindSongEmbeddingCut()
        if embedder.embedded(video=current, index=index) is True:
            near = self._embedding_rank(
                embedder=embedder, current=current, out_time=out_time, videos=videos, index=index,
                min_similarity=min_similarity, needed=needed, cursors=cursors, near=True,
            )
            if len(near) > 0:
                return near
            wide = self._embedding_rank(
                embedder=embedder, current=current, out_time=out_time, videos=videos, index=index,
                min_similarity=min_similarity, needed=needed, cursors=cursors, near=False,
            )
            if len(wide) > 0:
                return wide
        near_hash = self._hash_rank(
            finder=finder, current=current, out_time=out_time, videos=videos, grouped=grouped,
            max_distance=max_distance, needed=needed, cursors=cursors, near=True,
        )
        if len(near_hash) > 0:
            return near_hash
        return self._hash_rank(
            finder=finder, current=current, out_time=out_time, videos=videos, grouped=grouped,
            max_distance=max_distance, needed=needed, cursors=cursors, near=False,
        )

    def _embedding_rank(self, *, embedder, current, out_time, videos, index, min_similarity, needed, cursors, near):
        ranked = []
        for video in videos:
            found = embedder.call(
                current=current, out_time=out_time, videos=(video,), index=index, min_similarity=min_similarity,
                needed=needed, cursors=cursors, near=near,
            )
            if found is None:
                continue
            score = embedder.score(index=index, current=current, out_time=out_time, video=video, time=found[1])
            ranked.append((-score, video.path, found[1], SongCutChoice(video=video, to_seconds=found[1], distance=0)))
        ranked.sort()
        choices = []
        for _score, _path, _time, choice in ranked:
            choices.append(choice)
        return tuple(choices)

    def _hash_rank(self, *, finder, current, out_time, videos, grouped, max_distance, needed, cursors, near):
        ranked = []
        for video in videos:
            found = finder._hash(
                current=current, out_time=out_time, videos=(video,), grouped=grouped, max_distance=max_distance,
                needed=needed, cursors=cursors, near=near,
            )
            if found is None:
                continue
            ranked.append((found[2], video.path, found[1], SongCutChoice(video=video, to_seconds=found[1], distance=found[2])))
        ranked.sort()
        choices = []
        for _distance, _path, _time, choice in ranked:
            choices.append(choice)
        return tuple(choices)
