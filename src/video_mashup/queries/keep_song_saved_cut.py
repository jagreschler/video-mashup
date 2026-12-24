from video_mashup.queries.find_song_played_time import FindSongPlayedTime
from video_mashup.queries.find_song_shot_uses import FindSongShotUses


class KeepSongSavedCut:
    def call(
        self, *, settings, shots, current, out_time: float,
        video_b, picked_time: float, needed: float,
    ) -> float:
        reader = FindSongShotUses()
        uses = reader.call(
            shots=shots, settings=settings, current_path=current.path,
            out_time=out_time, extra_path=video_b.path,
        )
        player = FindSongPlayedTime()
        played = player.call(
            settings=settings, uses=uses, current=current, out_time=out_time,
            video_b=video_b, picked_time=picked_time, needed=needed,
        )
        return played
