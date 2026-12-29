import random

import pytest

from video_mashup.errors.no_photos_found import NoPhotosFound
from video_mashup.queries.pick_photos import PickPhotos


def test_pick_photos_raises_when_no_photos_are_given() -> None:
    picker = PickPhotos()
    rng = random.Random(0)
    with pytest.raises(NoPhotosFound, match="No photos found in the given folders"):
        picker.call(photos=(), count=1, rng=rng)
