from enum import IntEnum

HIGH_SEAMLESS_SCORE_LIMIT = 0.85
LOW_SEAMLESS_SCORE_LIMIT = 0.65


class SeamlessScoreGroup(IntEnum):
    HIGH = 0
    MEDIUM = 1
    LOW = 2
