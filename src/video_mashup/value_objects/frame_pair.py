from dataclasses import dataclass


@dataclass(frozen=True)
class FramePair:
    path_a: str
    time_a: float
    path_b: str
    time_b: float

    @classmethod
    def ordered(cls, *, path_a: str, time_a: float, path_b: str, time_b: float):
        left = (path_a, time_a)
        right = (path_b, time_b)
        if left <= right:
            return cls(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        return cls(path_a=path_b, time_a=time_b, path_b=path_a, time_b=time_a)
