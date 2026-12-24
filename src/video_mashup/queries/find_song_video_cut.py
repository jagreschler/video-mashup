from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.value_objects.song_cut_choice import SongCutChoice


class FindSongVideoCut:
    def call(self, *, current, out_time: float, video, index, grouped, max_distance: int, min_similarity: float, needed: float, cursors):
        embedder = FindSongEmbeddingCut()
        if embedder.embedded(video=current, index=index) is True:
            found = self._embedding(
                embedder=embedder, current=current, out_time=out_time, video=video, index=index,
                min_similarity=min_similarity, needed=needed, cursors=cursors,
            )
            if found is not None:
                return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])
        hasher = FindSongHashCut()
        found = hasher.call(
            current=current, out_time=out_time, videos=(video,), grouped=grouped, max_distance=max_distance,
            needed=needed, cursors=cursors, near=True,
        )
        if found is None:
            found = hasher.call(
                current=current, out_time=out_time, videos=(video,), grouped=grouped, max_distance=max_distance,
                needed=needed, cursors=cursors, near=False,
            )
        if found is None:
            return None
        return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])

    def _embedding(self, *, embedder, current, out_time, video, index, min_similarity, needed, cursors):
        found = embedder.call(
            current=current, out_time=out_time, videos=(video,), index=index, min_similarity=min_similarity,
            needed=needed, cursors=cursors, near=True,
        )
        if found is not None:
            return found
        return embedder.call(
            current=current, out_time=out_time, videos=(video,), index=index, min_similarity=min_similarity,
            needed=needed, cursors=cursors, near=False,
        )
