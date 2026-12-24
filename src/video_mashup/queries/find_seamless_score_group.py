import numpy as np

from video_mashup.value_objects.seamless_score_group import HIGH_SEAMLESS_SCORE_LIMIT
from video_mashup.value_objects.seamless_score_group import LOW_SEAMLESS_SCORE_LIMIT
from video_mashup.value_objects.seamless_score_group import SeamlessScoreGroup


class FindSeamlessScoreGroup:
    def call(self, *, score) -> SeamlessScoreGroup:
        checked = np.float32(score)
        high_limit = np.float32(HIGH_SEAMLESS_SCORE_LIMIT)
        medium_limit = np.float32(LOW_SEAMLESS_SCORE_LIMIT)
        if checked >= high_limit:
            return SeamlessScoreGroup.HIGH
        if checked >= medium_limit:
            return SeamlessScoreGroup.MEDIUM
        return SeamlessScoreGroup.LOW
