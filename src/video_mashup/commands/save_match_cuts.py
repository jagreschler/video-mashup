from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.match_cut_store import MatchCutStore


class SaveMatchCuts:
    def call(
        self, *, db_path: str, min_similarity: float = 0.65, max_distance: int = 10, group: str | None = None,
        paths: tuple[str, ...] | None = None, on_progress=None,
    ) -> int:
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            ids = []
            for video in videos:
                ids.append(video.id)
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        group_paths = None
        stamped = videos
        if group is not None:
            stamped = self._in_group(videos=videos, group=group)
        if paths is not None:
            stamped = self._in_paths(videos=videos, paths=paths)
        if group is not None or paths is not None:
            group_paths = set()
            for video in stamped:
                group_paths.add(video.path)
        finder = FindOrientationVideos()
        groups = finder.call(videos=videos, orientation=None)
        jobs = self._jobs(groups=groups, embeddings=embeddings, group_paths=group_paths)
        cuts = []
        kinds = []
        total = len(jobs)
        index = 0
        for kind, video_a, video_b in jobs:
            index = index + 1
            if on_progress is not None:
                on_progress(index, total, video_a.path, video_b.path)
            pair = self._pair(
                kind=kind, video_a=video_a, video_b=video_b, frames=frames, embeddings=embeddings,
                min_similarity=min_similarity, max_distance=max_distance,
            )
            if pair is None:
                continue
            for cut in pair.cuts:
                cuts.append(cut)
                kinds.append(kind)
        built = []
        for video in stamped:
            embedded = 0
            if len(embeddings.get(video.id, ())) > 0:
                embedded = 1
            built.append((video, embedded))
        saver = MatchCutStore(path=db_path)
        paths = None
        if group_paths is not None:
            paths = tuple(group_paths)
        saver.replace(
            cuts=tuple(cuts), kinds=tuple(kinds), videos=tuple(built),
            min_similarity=min_similarity, max_distance=max_distance, paths=paths,
        )
        return len(cuts)

    def _jobs(self, *, groups, embeddings, group_paths):
        jobs = []
        for videos in groups:
            embedded = []
            for video in videos:
                if len(embeddings.get(video.id, ())) > 0:
                    embedded.append(video)
            chosen = videos
            kind = "hash"
            if len(embedded) >= 2:
                chosen = tuple(embedded)
                kind = "embedding"
            for index, video_a in enumerate(chosen):
                for video_b in chosen[index + 1 :]:
                    if group_paths is not None:
                        inside = video_a.path in group_paths or video_b.path in group_paths
                        if inside is False:
                            continue
                    jobs.append((kind, video_a, video_b))
        return jobs

    def _pair(self, *, kind, video_a, video_b, frames, embeddings, min_similarity, max_distance):
        if kind == "embedding":
            finder = FindEmbeddingCuts()
            found = finder.call(
                videos=(video_a, video_b), embeddings=embeddings, min_similarity=min_similarity,
            )
        else:
            finder = FindMatchCuts()
            found = finder.call(
                videos=(video_a, video_b), frames=frames, max_distance=max_distance,
            )
        if len(found) == 0:
            return None
        return found[0]

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)

    def _in_paths(self, *, videos, paths: tuple[str, ...]):
        wanted = set(paths)
        chosen = []
        for video in videos:
            if video.path in wanted:
                chosen.append(video)
        return tuple(chosen)
