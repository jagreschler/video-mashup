class FindSongShotUses:
    def call(self, *, shots, current_path: str, video_path: str):
        pair_count = 0
        earlier = []
        index = 1
        while index < len(shots):
            if self._pair(shots[index - 1].video_path, shots[index].video_path, current_path, video_path) is True:
                pair_count = pair_count + 1
            index = index + 1
        if len(shots) > 0 and self._pair(shots[-1].video_path, current_path, current_path, video_path) is True:
            pair_count = pair_count + 1
        for shot in shots:
            if shot.video_path == video_path:
                earlier.append((shot.in_seconds, shot.out_seconds))
        return pair_count, tuple(earlier)

    def overlaps(self, *, earlier, landing: float, needed: float) -> int:
        end = landing + needed
        count = 0
        for start, stop in earlier:
            if landing < stop and start < end:
                count = count + 1
        return count

    def _pair(self, left: str, right: str, path_a: str, path_b: str) -> bool:
        if left == path_a and right == path_b:
            return True
        if left == path_b and right == path_a:
            return True
        return False
