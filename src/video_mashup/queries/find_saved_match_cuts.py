from video_mashup.queries.find_cached_refined_cut import FindCachedRefinedCut
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.repositories.match_cut_store import MatchCutStore
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


class FindSavedMatchCuts:
    def call(
        self, *, db_path: str, videos, embeddings, min_similarity: float, different_dates: bool, same_name: bool,
        refined_cuts,
    ):
        embedded = []
        for video in videos:
            if len(embeddings.get(video.id, ())) > 0:
                embedded.append(video)
        if len(embedded) < 2:
            return None
        store = MatchCutStore(path=db_path)
        built = store.built_videos()
        saved_settings = None
        for video in embedded:
            stamp = built.get(video.path)
            if stamp is None:
                return None
            if stamp[0] != video.mtime_ns or stamp[1] != video.file_size or stamp[2] != video.sample_fps:
                return None
            if stamp[3] != 1:
                return None
            settings = (stamp[4], stamp[5])
            if saved_settings is None:
                saved_settings = settings
            elif settings != saved_settings:
                return None
        if saved_settings is None or min_similarity < saved_settings[0]:
            return None
        cuts = store.load_cuts(kind="embedding")
        return self._pairs(
            videos=tuple(embedded), cuts=cuts, min_similarity=min_similarity, different_dates=different_dates,
            same_name=same_name, refined_cuts=refined_cuts,
        )

    def _pairs(self, *, videos, cuts, min_similarity, different_dates, same_name, refined_cuts):
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        grouped = {}
        for cut in cuts:
            if cut.path_a not in by_path or cut.path_b not in by_path:
                continue
            kept = self._kept(
                cut=cut, videos=by_path, min_similarity=min_similarity, different_dates=different_dates,
                same_name=same_name, refined_cuts=refined_cuts,
            )
            if kept is None:
                continue
            key = (kept.path_a, kept.path_b)
            grouped.setdefault(key, []).append(kept)
        pairs = []
        for key, pair_cuts in grouped.items():
            pair_cuts.sort(key=self._score_key)
            pairs.append(CandidatePair(
                path_a=key[0], path_b=key[1], cuts=tuple(pair_cuts), best_distance=0, average_distance=0.0,
            ))
        return tuple(pairs)

    def _kept(self, *, cut, videos, min_similarity, different_dates, same_name, refined_cuts):
        if different_dates is True:
            finder = FindVideoDate()
            left = videos[cut.path_a]
            right = videos[cut.path_b]
            if finder.call(path=left.path, mtime_ns=left.mtime_ns) == finder.call(path=right.path, mtime_ns=right.mtime_ns):
                return None
        if same_name is True:
            namer = FindFilenameTokens()
            if namer.shares(path_a=cut.path_a, path_b=cut.path_b) is False:
                return None
        time_a, time_b, similarity = cut.time_a, cut.time_b, cut.similarity
        cached = self._cached(
            refined_cuts=refined_cuts, path_a=cut.path_a, path_b=cut.path_b, time_a=time_a, time_b=time_b,
        )
        if cached is not None:
            time_a, time_b, cached_score = cached
            cosine = 0.0 if similarity is None else similarity
            similarity = 0.5 * cosine + 0.5 * cached_score
        if similarity is None or similarity < min_similarity:
            return None
        return MatchCut(
            path_a=cut.path_a, path_b=cut.path_b, time_a=time_a, time_b=time_b, distance=cut.distance,
            similarity=similarity,
        )

    def _cached(self, *, refined_cuts, path_a, path_b, time_a, time_b):
        finder = FindCachedRefinedCut()
        found = finder.call(
            refined_cuts=refined_cuts, path_a=path_a, path_b=path_b, time_a=time_a, time_b=time_b,
        )
        if found is None:
            return None
        if found.path_a == path_a and found.path_b == path_b:
            return found.refined_out, found.refined_in, found.similarity
        return found.refined_in, found.refined_out, found.similarity

    def _score_key(self, cut: MatchCut) -> float:
        if cut.similarity is None:
            return 1.0
        return -cut.similarity
