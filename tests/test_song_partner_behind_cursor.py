import numpy as np

from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame

BLOB = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()


def test_a_partner_behind_the_last_shot_gives_no_cut() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=4.0)
    frames = (
        StoredFrame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        StoredFrame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        StoredFrame(video_id=2, time=0.0, fingerprint="0000000000000000"),
        StoredFrame(video_id=2, time=2.0, fingerprint="0000000000000000"),
    )
    grouper = GroupStoredFrames()
    grouped = grouper.call(frames=frames)
    embeddings = {1: ((0.0, BLOB), (2.0, BLOB)), 2: ((0.0, BLOB), (2.0, BLOB))}
    settings = song_settings(videos=(beach, sunset), grouped=grouped, embeddings=embeddings)
    shots = (
        MashupShot(
            index=1, video_path=beach.path, in_seconds=0.0, out_seconds=2.0, duration_seconds=2.0,
            transition_out=ShotTransition(type="match", distance=0, from_seconds=2.0, to_seconds=0.0),
        ),
        MashupShot(
            index=2, video_path=sunset.path, in_seconds=0.0, out_seconds=2.0, duration_seconds=2.0,
            transition_out=ShotTransition(type="match", distance=0, from_seconds=2.0, to_seconds=0.0),
        ),
    )
    finder = FindSongEmbeddingCut()
    found = finder.call(
        current=beach, out_time=2.0, videos=(sunset,), settings=settings, needed=2.0, shots=shots,
    )
    assert found is None
