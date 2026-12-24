class SongClipsStayInOrder:
    def call(self, *, shots, index: int, start: float) -> bool:
        current = shots[index]
        stop = start + current.duration_seconds
        previous = self._previous(shots=shots, index=index, path=current.video_path)
        following = self._following(shots=shots, index=index, path=current.video_path)
        if previous is not None:
            was_in_order = current.in_seconds + 0.0005 >= previous.out_seconds
            if was_in_order is True:
                stays_in_order = start + 0.0005 >= previous.out_seconds
                if stays_in_order is False:
                    return False
        if following is not None:
            was_in_order = following.in_seconds + 0.0005 >= current.out_seconds
            if was_in_order is True:
                stays_in_order = following.in_seconds + 0.0005 >= stop
                if stays_in_order is False:
                    return False
        return True

    def _previous(self, *, shots, index: int, path: str):
        found = None
        step = index - 1
        while step >= 0:
            shot = shots[step]
            if shot.video_path == path:
                found = shot
                break
            step = step - 1
        return found

    def _following(self, *, shots, index: int, path: str):
        found = None
        step = index + 1
        while step < len(shots):
            shot = shots[step]
            if shot.video_path == path:
                found = shot
                break
            step = step + 1
        return found
