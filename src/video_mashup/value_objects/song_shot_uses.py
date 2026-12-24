from dataclasses import dataclass
from dataclasses import field

from video_mashup.value_objects.frame_pair import FramePair


@dataclass(frozen=True)
class SongShotUses:
    source_time: float | None
    partners: dict
    uses: dict
    video_cuts: dict
    earlier_by_path: dict
    times_by_path: dict
    pair_uses: dict = field(default_factory=dict)
    earliest_starts: dict = field(default_factory=dict)

    def partner(self, *, path: str, frame_time: float, other_path: str):
        return self.partners.get((path, frame_time, other_path))

    def taken(self, *, path: str, frame_time: float, other_path: str, source_time: float) -> bool:
        held = self.partners.get((path, frame_time, other_path))
        if held is None:
            return False
        if held == source_time:
            return False
        return True

    def allows(self, *, path_a: str, time_a: float, path_b: str, time_b: float) -> bool:
        held = self.partner(path=path_a, frame_time=time_a, other_path=path_b)
        if held is not None and held != time_b:
            return False
        if held is None and self.taken(
            path=path_b, frame_time=time_b, other_path=path_a, source_time=time_a,
        ) is True:
            return False
        return True

    def uses_of(self, *, path_a: str, time_a: float, path_b: str, time_b: float) -> int:
        song_uses = self.uses.get((path_a, time_a, path_b, time_b), 0)
        forward = FramePair(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        backward = FramePair(path_a=path_b, time_a=time_b, path_b=path_a, time_b=time_a)
        saved_forward = self.pair_uses.get(forward, 0)
        saved_backward = self.pair_uses.get(backward, 0)
        return song_uses + saved_forward + saved_backward

    def cuts_between(self, *, path_a: str, path_b: str) -> int:
        return self.video_cuts.get((path_a, path_b), 0)

    def earliest_start(self, *, path: str) -> float:
        found = self.earliest_starts.get(path)
        if found is None:
            return 0.0
        return found

    def earlier(self, *, video_path: str):
        found = self.earlier_by_path.get(video_path)
        if found is None:
            return ()
        return found

    def overlaps(self, *, earlier, landing: float, needed: float) -> int:
        end = landing + needed
        count = 0
        for start, stop in earlier:
            if landing < stop and start < end:
                count = count + 1
        return count
