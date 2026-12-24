from video_mashup.value_objects.recap_piece import RecapPiece


class TrimSongRecapPieces:
    def call(self, *, pieces: tuple[RecapPiece, ...], target: float) -> tuple[RecapPiece, ...]:
        capped = self._cap(pieces=pieces, target=target)
        return self._trim(pieces=capped, target=target)

    def _cap(self, *, pieces: tuple[RecapPiece, ...], target: float) -> tuple[RecapPiece, ...]:
        capped = []
        for piece in pieces:
            length = piece.duration_seconds
            if length > 1.0:
                length = 1.0
            capped.append(self._shorten(piece=piece, length=length))
        if self._duration(pieces=tuple(capped)) + 0.0005 < target:
            return pieces
        return tuple(capped)

    def _trim(self, *, pieces: tuple[RecapPiece, ...], target: float) -> tuple[RecapPiece, ...]:
        excess = self._duration(pieces=pieces) - target
        if excess <= 0.0005 or len(pieces) == 0:
            return pieces
        floors = []
        spare = 0.0
        for piece in pieces:
            floor = self._floor(piece=piece)
            floors.append(floor)
            spare = spare + (piece.duration_seconds - floor)
        if spare <= 0:
            return pieces
        if excess > spare:
            excess = spare
        trimmed = []
        left = excess
        for index, piece in enumerate(pieces):
            room = piece.duration_seconds - floors[index]
            cut = excess / len(pieces)
            if cut > room:
                cut = room
            if cut > left:
                cut = left
            trimmed.append(self._shorten(piece=piece, length=piece.duration_seconds - cut))
            left = left - cut
        if left > 0.0005:
            trimmed = self._trim_more(pieces=trimmed, floors=floors, excess=left)
        return tuple(trimmed)

    def _trim_more(self, *, pieces, floors, excess: float):
        trimmed = list(pieces)
        left = excess
        for index, piece in enumerate(trimmed):
            room = piece.duration_seconds - floors[index]
            if room <= 0 or left <= 0:
                continue
            cut = room if room < left else left
            trimmed[index] = self._shorten(piece=piece, length=piece.duration_seconds - cut)
            left = left - cut
        return trimmed

    def _floor(self, *, piece: RecapPiece) -> float:
        floor = 0.5
        if piece.shot_duration < 0.5:
            return piece.duration_seconds
        if piece.duration_seconds < floor:
            floor = piece.duration_seconds
        if piece.shot_duration <= 1.0:
            nearly = piece.shot_duration - 0.15
            if piece.duration_seconds < nearly:
                nearly = piece.duration_seconds
            if nearly > floor:
                floor = nearly
        return floor

    def _shorten(self, *, piece: RecapPiece, length: float) -> RecapPiece:
        return RecapPiece(
            video_path=piece.video_path, in_seconds=piece.in_seconds, out_seconds=piece.in_seconds + length,
            duration_seconds=length, shot_index=piece.shot_index, shot_duration=piece.shot_duration,
            shot_out=piece.shot_out,
        )

    def _duration(self, *, pieces) -> float:
        total = 0.0
        for piece in pieces:
            total = total + piece.duration_seconds
        return total
