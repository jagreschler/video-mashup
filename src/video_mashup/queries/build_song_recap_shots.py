from video_mashup.value_objects.mashup_shot import MashupShot


class BuildSongRecapShots:
    def call(self, *, shots: tuple[MashupShot, ...], recap_length: float) -> tuple[MashupShot, ...]:
        if len(shots) == 0 or recap_length <= 0:
            return ()
        piece = 1.0
        if recap_length < piece:
            piece = recap_length
        candidates = self._candidates(shots=shots, piece=piece)
        chosen = self._spread(candidates=candidates, recap_length=recap_length, piece=piece)
        return self._recap_shots(chosen=chosen, start_index=len(shots) + 1)

    def _candidates(self, *, shots, piece: float):
        candidates = []
        for shot in shots:
            cursor = shot.in_seconds
            while cursor + 0.0005 < shot.out_seconds:
                end = cursor + piece
                if end > shot.out_seconds:
                    end = shot.out_seconds
                length = round(end - cursor, 3)
                if length <= 0:
                    break
                start = round(cursor, 3)
                candidates.append((len(candidates), shot.video_path, start, round(start + length, 3), length))
                cursor = cursor + length
        return candidates

    def _spread(self, *, candidates, recap_length: float, piece: float):
        available = 0.0
        for candidate in candidates:
            available = available + candidate[4]
        target = recap_length
        if available < target:
            target = available
        wanted = 0
        covered = 0.0
        while covered + 0.0005 < target and wanted < len(candidates):
            wanted = wanted + 1
            covered = covered + piece
        indexes = self._even_indexes(count=len(candidates), wanted=wanted)
        chosen = []
        for index in indexes:
            chosen.append(candidates[index])
        chosen = self._fill(candidates=candidates, chosen=chosen, indexes=indexes, target=target)
        return self._trim(chosen=chosen, target=target)

    def _even_indexes(self, *, count: int, wanted: int):
        if wanted <= 0 or count == 0:
            return []
        if wanted >= count:
            indexes = []
            for index in range(count):
                indexes.append(index)
            return indexes
        if wanted == 1:
            return [0]
        indexes = []
        last = count - 1
        span = wanted - 1
        for step in range(wanted):
            index = int(round(step * last / span))
            if len(indexes) == 0 or indexes[-1] != index:
                indexes.append(index)
        return indexes

    def _fill(self, *, candidates, chosen, indexes, target: float):
        total = 0.0
        for clip in chosen:
            total = total + clip[4]
        if total + 0.0005 >= target:
            return chosen
        used = set(indexes)
        filled = list(chosen)
        for index, candidate in enumerate(candidates):
            if index in used:
                continue
            filled.append(candidate)
            used.add(index)
            total = total + candidate[4]
            if total + 0.0005 >= target:
                break
        filled.sort(key=self._order_key)
        return filled

    def _trim(self, *, chosen, target: float):
        kept = []
        total = 0.0
        for clip in chosen:
            if total + 0.0005 >= target:
                break
            order, path, start, end, length = clip
            remaining = round(target - total, 3)
            if length > remaining + 0.0005:
                length = remaining
                end = round(start + length, 3)
            kept.append((order, path, start, end, length))
            total = total + length
        return kept

    def _recap_shots(self, *, chosen, start_index: int) -> tuple[MashupShot, ...]:
        shots = []
        index = start_index
        for _order, path, start, end, length in chosen:
            shots.append(
                MashupShot(
                    index=index, video_path=path, in_seconds=start, out_seconds=end,
                    duration_seconds=length, transition_out=None,
                )
            )
            index = index + 1
        return tuple(shots)

    def _order_key(self, clip) -> int:
        return clip[0]
