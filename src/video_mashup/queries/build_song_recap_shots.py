from video_mashup.queries.build_song_recap_pieces import BuildSongRecapPieces
from video_mashup.queries.pick_song_recap_pieces import PickSongRecapPieces
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.recap_piece import RecapPiece


class BuildSongRecapShots:
    def call(self, *, shots: tuple[MashupShot, ...], recap_length: float) -> tuple[MashupShot, ...]:
        available = 0.0
        for shot in shots:
            available = available + shot.duration_seconds
        if len(shots) == 0 or recap_length <= 0 or available <= 0:
            return ()
        target = recap_length
        if available < target:
            target = available
        whole_song = target + 0.0005 >= available
        splitter = BuildSongRecapPieces()
        pieces = splitter.call(shots=shots, whole_song=whole_song)
        picker = PickSongRecapPieces()
        picked = picker.call(pieces=pieces, target=target)
        return self._shots(pieces=picked, start_index=len(shots) + 1, target=target)

    def _shots(self, *, pieces: tuple[RecapPiece, ...], start_index: int, target: float) -> tuple[MashupShot, ...]:
        shots = []
        index = start_index
        total = 0.0
        for piece in pieces:
            start = round(piece.in_seconds, 3)
            length = round(piece.duration_seconds, 3)
            if piece.shot_duration >= 0.5 and length < 0.5:
                length = 0.5
            if piece.shot_duration < 0.5:
                length = round(piece.shot_duration, 3)
            end = round(start + length, 3)
            if end > piece.shot_out:
                end = piece.shot_out
            length = round(end - start, 3)
            shots.append(
                MashupShot(
                    index=index, video_path=piece.video_path, in_seconds=start, out_seconds=end,
                    duration_seconds=length, transition_out=None, recap=True,
                )
            )
            total = total + length
            index = index + 1
        if len(shots) == 0:
            return ()
        drift = round(target - total, 3)
        if abs(drift) >= 0.001:
            last = shots[-1]
            end = round(last.out_seconds + drift, 3)
            if end > pieces[-1].shot_out:
                end = pieces[-1].shot_out
            length = round(end - last.in_seconds, 3)
            keeps_floor = length + 0.0005 >= 0.5 or last.duration_seconds < 0.5
            if end > last.in_seconds and keeps_floor is True:
                shots[-1] = MashupShot(
                    index=last.index, video_path=last.video_path, in_seconds=last.in_seconds, out_seconds=end,
                    duration_seconds=length, transition_out=None, recap=True,
                )
        return tuple(shots)
