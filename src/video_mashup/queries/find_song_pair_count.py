class FindSongPairCount:
    def call(self, *, pair_counts, path_a: str, path_b: str) -> int:
        if pair_counts is None:
            return 0
        if path_a < path_b:
            key = (path_a, path_b)
        else:
            key = (path_b, path_a)
        found = pair_counts.get(key)
        if found is None:
            return 0
        return found
