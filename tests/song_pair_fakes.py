import numpy as np

from video_builders import write_video
from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.refined_cut import RefinedCut
from video_mashup.value_objects.seamless_score_group import LOW_SEAMLESS_SCORE_LIMIT
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_search_settings import SongSearchSettings
from video_mashup.value_objects.stored_frame import StoredFrame

BLOB = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
STAMPS = (0.0, 2.0, 4.0, 6.0)


def video(*, video_id: int, name: str, duration: float, path: str | None = None) -> CachedVideo:
    chosen = path
    if chosen is None:
        chosen = f"/videos/{name}"
    return CachedVideo(
        id=video_id, path=chosen, file_size=10, mtime_ns=1, fps=10.0, duration=duration, sample_fps=2.0,
    )


def frames_for(*, videos, stamps=STAMPS):
    frames = []
    for item in videos:
        for stamp in stamps:
            frames.append(StoredFrame(video_id=item.id, time=stamp, fingerprint="0000000000000000"))
    return tuple(frames)


def grouped_for(*, videos, stamps=STAMPS):
    grouper = GroupStoredFrames()
    frames = frames_for(videos=videos, stamps=stamps)
    return grouper.call(frames=frames)


def embeddings_for(*, videos, stamps=STAMPS):
    embeddings = {}
    for item in videos:
        rows = []
        for stamp in stamps:
            rows.append((stamp, BLOB))
        embeddings[item.id] = tuple(rows)
    return embeddings


def shot(*, index: int, path: str, start: float, duration: float, to_seconds: float | None) -> MashupShot:
    stop = round(start + duration, 3)
    transition = None
    if to_seconds is not None:
        transition = ShotTransition(type="match", distance=0, from_seconds=stop, to_seconds=to_seconds)
    return MashupShot(
        index=index, video_path=path, in_seconds=start, out_seconds=stop,
        duration_seconds=duration, transition_out=transition,
    )


def times_by_path(*, videos, grouped):
    found = {}
    for item in videos:
        times = []
        for frame in grouped.get(item.id, []):
            times.append(frame.time)
        found[item.path] = tuple(times)
    return found


def _nearest(*, times, moment: float) -> float:
    best_time = times[0]
    best_gap = abs(best_time - moment)
    for frame_time in times:
        gap = abs(frame_time - moment)
        if gap < best_gap or (gap == best_gap and frame_time < best_time):
            best_time = frame_time
            best_gap = gap
    return best_time


def pairs_are_unique(*, shots, videos, grouped) -> bool:
    times = times_by_path(videos=videos, grouped=grouped)
    partners = {}
    for shot, following in zip(shots, shots[1:]):
        left_times = times[shot.video_path]
        right_times = times[following.video_path]
        left = _nearest(times=left_times, moment=shot.out_seconds)
        right = _nearest(times=right_times, moment=following.in_seconds)
        held = partners.get((shot.video_path, left, following.video_path))
        if held is not None and held != right:
            return False
        held_back = partners.get((following.video_path, right, shot.video_path))
        if held_back is not None and held_back != left:
            return False
        partners[(shot.video_path, left, following.video_path)] = right
        partners[(following.video_path, right, shot.video_path)] = left
    return True


def library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return videos, frames_for(videos=videos), embeddings_for(videos=videos)


def song_settings(
    *, videos, grouped, embeddings=None, max_distance: int = 10, min_similarity: float = LOW_SEAMLESS_SCORE_LIMIT,
    refined_cuts=None, max_videos: int = 8, clear_starts: bool = False,
) -> SongSearchSettings:
    chosen = embeddings
    if chosen is None:
        chosen = {}
    indexer = BuildEmbeddingIndex()
    index = indexer.call(embeddings=chosen)
    return SongSearchSettings(
        videos=videos, grouped=grouped, durations=(2.0, 2.0), max_distance=max_distance,
        max_videos=max_videos, embedding_index=index, different_dates=False, same_name=False,
        min_similarity=min_similarity, refined_cuts=refined_cuts, clear_starts=clear_starts,
    )


def plan(*, videos, frames, embeddings, refined_cuts=None, refine=False, durations=(2.0, 2.0, 2.0, 2.0)):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=frames, durations=durations,
        max_distance=10, max_videos=2, refine=refine, embeddings=embeddings, refined_cuts=refined_cuts,
    )


def saved_cut(*, path_a, path_b, coarse_out, coarse_in, refined_in):
    return RefinedCut(
        path_a=path_a, path_b=path_b, coarse_out=coarse_out, coarse_in=coarse_in,
        refined_out=coarse_out, refined_in=refined_in, similarity=0.9,
    )


def write_clip(*, path, color, frames: int = 40, fps: float = 10.0) -> None:
    picture = np.zeros((48, 64, 3), dtype=np.uint8)
    picture[:] = color
    images = []
    for _index in range(frames):
        images.append(picture)
    write_video(path=path, frames=images, fps=fps)
