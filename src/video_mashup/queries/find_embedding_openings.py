_MAX_OPENINGS = 25


class FindEmbeddingOpenings:
    def call(self, *, videos, pairs, min_shot: float, by_path, used_count: int):
        ranked = []
        for pair in pairs:
            for cut in pair.cuts:
                score = 0.0 if cut.similarity is None else cut.similarity
                for path, cut_time in ((cut.path_a, cut.time_a), (cut.path_b, cut.time_b)):
                    video = by_path.get(path)
                    if video is None:
                        continue
                    start = cut_time - min_shot
                    if cut_time < min_shot or start < 0:
                        start = 0.0
                    ranked.append((-score, -(video.duration - start), video.path, start, video))
        ranked.sort(key=self._opening_key)
        chosen = []
        seen = set()
        for item in ranked:
            key = (item[4].path, item[3])
            if key in seen:
                continue
            seen.add(key)
            chosen.append((item[4], item[3]))
            raw_limit = 15 + used_count * 5
            limit = raw_limit
            if limit > _MAX_OPENINGS:
                limit = _MAX_OPENINGS
            if len(chosen) >= limit:
                break
        if len(chosen) == 0:
            ordered = sorted(videos, key=self._path_key)
            return ((ordered[0], 0.0),)
        return tuple(chosen)

    def _opening_key(self, item):
        return item[:4]

    def _path_key(self, video) -> str:
        return video.path
