class BuildSongPairKey:
    def call(self, *, path_a: str, path_b: str) -> tuple[str, str]:
        if path_a < path_b:
            return (path_a, path_b)
        return (path_b, path_a)
