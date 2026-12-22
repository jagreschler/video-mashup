from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.find_saved_match_cuts import FindSavedMatchCuts
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.refined_cut_cache import RefinedCutCache


class LoadPlanPairs:
    def call(
        self, *, db_path: str, video_names: tuple[str, ...], min_similarity: float, different_dates: bool,
        group: str | None, name: str | None, same_name: bool, orientation: str | None,
    ):
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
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
        embedded = []
        for video in chosen:
            if len(embeddings.get(video.id, ())) > 0:
                embedded.append(video)
        if len(embedded) < 2:
            return None
        cache = RefinedCutCache(path=db_path)
        refined = cache.load_all()
        saved = FindSavedMatchCuts()
        reused = saved.call(
            db_path=db_path, videos=tuple(embedded), embeddings=embeddings, min_similarity=min_similarity,
            different_dates=different_dates, same_name=same_name, refined_cuts=refined,
        )
        if reused is not None:
            return reused
        cuts = FindEmbeddingCuts()
        finder = FindOrientationVideos()
        groups = finder.call(videos=tuple(embedded), orientation=orientation)
        found = []
        for videos in groups:
            group_cuts = cuts.call(
                videos=videos, embeddings=embeddings, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, refined_cuts=refined,
            )
            found.extend(group_cuts)
        return tuple(found)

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
