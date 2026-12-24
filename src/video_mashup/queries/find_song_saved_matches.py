from video_mashup.repositories.match_cut_store import MatchCutStore
from video_mashup.value_objects.candidate_pair import CandidatePair


class FindSongSavedMatches:
    def call(self, *, db_path: str, videos):
        paths = set()
        for video in videos:
            paths.add(video.path)
        store = MatchCutStore(path=db_path)
        cuts = []
        for kind in ("embedding", "hash"):
            loaded = store.load_cuts(kind=kind)
            for cut in loaded:
                if cut.path_a in paths and cut.path_b in paths:
                    cuts.append(cut)
        grouped = {}
        for cut in cuts:
            key = (cut.path_a, cut.path_b)
            grouped.setdefault(key, []).append(cut)
        pairs = []
        for key, pair_cuts in grouped.items():
            best = pair_cuts[0].distance
            for cut in pair_cuts:
                if cut.distance < best:
                    best = cut.distance
            pairs.append(CandidatePair(
                path_a=key[0], path_b=key[1], cuts=tuple(pair_cuts),
                best_distance=best, average_distance=float(best),
            ))
        return tuple(pairs)
