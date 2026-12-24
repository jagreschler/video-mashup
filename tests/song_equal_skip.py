import numpy as np

from song_pair_fakes import grouped_for
from song_pair_fakes import video

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
NEAR = np.array([0.9, 0.435889894, 0.0, 0.0], dtype=np.float16).tobytes()


def equal_skip():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH))
    near = ((0.0, NEAR), (2.0, NEAR), (4.0, NEAR), (6.0, NEAR))
    embeddings = {1: rows, 2: rows, 3: near}
    return beach, sunset, hike, videos, grouped_for(videos=videos), embeddings
