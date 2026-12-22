from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.save_match_cuts import SaveMatchCuts
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.find_saved_match_cuts import FindSavedMatchCuts
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.match_cut_store import MatchCutStore


class EnsureMatchCuts:
    def call(
        self, *, db_path: str, min_similarity: float, max_distance: int, group: str | None = None,
        name: str | None = None, video_names: tuple[str, ...] = (), on_progress=None,
    ) -> None:
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
        videos, embeddings = self._chosen(
            db_path=db_path, group=group, name=name, video_names=video_names,
        )
        embedded = []
        for video in videos:
            if len(embeddings.get(video.id, ())) > 0:
                embedded.append(video)
        if len(embedded) < 2:
            return
        saved = FindSavedMatchCuts()
        reused = saved.call(
            db_path=db_path, videos=tuple(embedded), embeddings=embeddings, min_similarity=min_similarity,
            different_dates=False, same_name=False, refined_cuts=None,
        )
        if reused is not None:
            return
        store = MatchCutStore(path=db_path)
        built = store.built_videos()
        printer = on_progress
        if printer is None:
            printer = self._progress
        saver = SaveMatchCuts()
        if len(built) == 0:
            saver.call(
                db_path=db_path, min_similarity=min_similarity, max_distance=max_distance, on_progress=printer,
            )
            return
        target_similarity, target_distance = self._target(
            videos=tuple(embedded), embeddings=embeddings, built=built,
            min_similarity=min_similarity, max_distance=max_distance,
        )
        refresh = self._refresh_paths(
            videos=videos, embeddings=embeddings, built=built,
            min_similarity=target_similarity, max_distance=target_distance,
        )
        if len(refresh) == 0:
            refresh = self._paths(videos=videos)
        saver.call(
            db_path=db_path, min_similarity=target_similarity, max_distance=target_distance,
            paths=refresh, on_progress=printer,
        )

    def _chosen(self, *, db_path, group, name, video_names):
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            if group is not None:
                videos = self._in_group(videos=videos, group=group)
            if name is not None:
                videos = self._named(videos=videos, name=name)
            finder = FindPlanVideos()
            chosen = finder.call(videos=videos, frames=frames, names=video_names)
            ids = []
            for video in chosen:
                ids.append(video.id)
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        return chosen, embeddings

    def _target(self, *, videos, embeddings, built, min_similarity, max_distance):
        shared = None
        for video in videos:
            stamp = built.get(video.path)
            if stamp is None or self._stale(stamp=stamp, video=video, embeddings=embeddings):
                continue
            settings = (stamp[4], stamp[5])
            if shared is None:
                shared = settings
            elif settings != shared:
                return min_similarity, max_distance
        if shared is None or min_similarity < shared[0]:
            return min_similarity, max_distance
        return shared

    def _refresh_paths(self, *, videos, embeddings, built, min_similarity, max_distance):
        refresh = []
        for video in videos:
            stamp = built.get(video.path)
            if stamp is None or self._stale(stamp=stamp, video=video, embeddings=embeddings):
                refresh.append(video.path)
                continue
            if stamp[4] != min_similarity or stamp[5] != max_distance:
                refresh.append(video.path)
        return tuple(refresh)

    def _stale(self, *, stamp, video, embeddings) -> bool:
        if stamp[0] != video.mtime_ns or stamp[1] != video.file_size or stamp[2] != video.sample_fps:
            return True
        embedded = 0
        if len(embeddings.get(video.id, ())) > 0:
            embedded = 1
        return stamp[3] != embedded

    def _paths(self, *, videos):
        paths = []
        for video in videos:
            paths.append(video.path)
        return tuple(paths)

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)

    def _named(self, *, videos, name: str):
        needle = name.lower()
        chosen = []
        for video in videos:
            file_path = Path(video.path)
            stem = file_path.stem
            lowered = stem.lower()
            if needle in lowered:
                chosen.append(video)
        return tuple(chosen)

    def _progress(self, index: int, total: int, path_a: str, path_b: str) -> None:
        name_a = Path(path_a).name
        name_b = Path(path_b).name
        print(f"[{index}/{total}] {name_a} {name_b}", flush=True)
