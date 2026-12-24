from dataclasses import dataclass


@dataclass(frozen=True)
class SongHistoryCounts:
    pair_counts: tuple[tuple[tuple[str, str], int], ...]
    opening_counts: tuple[tuple[str, int], ...]
