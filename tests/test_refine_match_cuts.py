from pathlib import Path

import cv2

from refine_videos import split_frame
from refine_videos import write_switch_video
from video_builders import patterned_frame
from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.queries.extract_frame_features import ExtractFrameFeatures
from video_mashup.queries.score_frame_similarity import ScoreFrameSimilarity


def test_refine_snaps_offset_hash_cut_to_native_frame(tmp_path: Path) -> None:
    fps = 20.0
    switch_at = 2.25
    before_a = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    before_b = split_frame(left=(255, 0, 0), right=(0, 0, 0))
    after = patterned_frame(kind="checker")
    path_a = tmp_path / "a.mp4"
    path_b = tmp_path / "b.mp4"
    write_switch_video(
        path=path_a,
        before=before_a,
        after=after,
        switch_at=switch_at,
        fps=fps,
        frame_count=80,
    )
    write_switch_video(
        path=path_b,
        before=before_b,
        after=after,
        switch_at=switch_at,
        fps=fps,
        frame_count=80,
    )
    refiner = RefineMatchCut()
    refined = refiner.call(
        path_a=str(path_a),
        path_b=str(path_b),
        out_seconds=2.0,
        in_seconds=2.0,
        duration_a=4.0,
        duration_b=4.0,
        current_in=0.0,
        min_shot=1.0,
        max_shot=5.0,
        remaining=8.0,
    )
    assert refined is not None
    out_seconds, in_seconds, similarity = refined
    assert abs(out_seconds - 2.0) >= 0.2
    assert abs(in_seconds - 2.0) >= 0.2
    assert similarity >= 0.99


def test_similarity_rejects_false_color_match_and_keeps_true_match() -> None:
    scorer = ScoreFrameSimilarity()
    checker = patterned_frame(kind="checker")
    same = scorer.call(left=checker, right=checker)
    red = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    green = split_frame(left=(0, 130, 0), right=(0, 0, 0))
    false_match = scorer.call(left=red, right=green)
    assert same >= 0.65
    assert false_match < 0.65


def test_feature_score_matches_raw_frame_similarity() -> None:
    extractor = ExtractFrameFeatures()
    scorer = ScoreFrameSimilarity()
    checker = patterned_frame(kind="checker")
    circle = patterned_frame(kind="circle")
    red = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    green = split_frame(left=(0, 130, 0), right=(0, 0, 0))
    pairs = ((checker, checker), (checker, circle), (red, green), (red, red))
    for left, right in pairs:
        raw = scorer.call(left=left, right=right)
        featured = scorer.score_features(
            left=extractor.call(frame=left),
            right=extractor.call(frame=right),
        )
        assert featured == raw


def _frame_at(*, path: Path, seconds: float):
    capture = cv2.VideoCapture(str(path))
    chosen = None
    try:
        while True:
            milliseconds = float(capture.get(cv2.CAP_PROP_POS_MSEC))
            ok, frame = capture.read()
            if ok is False:
                break
            time = milliseconds / 1000.0
            if abs(time - seconds) < 0.03:
                chosen = frame
                break
            if time > seconds + 0.05:
                break
    finally:
        capture.release()
    return chosen


def test_refine_score_matches_raw_similarity_of_chosen_frames(tmp_path: Path) -> None:
    fps = 20.0
    switch_at = 2.25
    before_a = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    before_b = split_frame(left=(255, 0, 0), right=(0, 0, 0))
    after = patterned_frame(kind="checker")
    path_a = tmp_path / "sunset-a.mp4"
    path_b = tmp_path / "sunset-b.mp4"
    write_switch_video(
        path=path_a, before=before_a, after=after, switch_at=switch_at, fps=fps, frame_count=80,
    )
    write_switch_video(
        path=path_b, before=before_b, after=after, switch_at=switch_at, fps=fps, frame_count=80,
    )
    refiner = RefineMatchCut()
    refined = refiner.call(
        path_a=str(path_a), path_b=str(path_b), out_seconds=2.0, in_seconds=2.0,
        duration_a=4.0, duration_b=4.0, current_in=0.0, min_shot=1.0, max_shot=5.0, remaining=8.0,
    )
    assert refined is not None
    out_seconds, in_seconds, similarity = refined
    frame_a = _frame_at(path=path_a, seconds=out_seconds)
    frame_b = _frame_at(path=path_b, seconds=in_seconds)
    assert frame_a is not None
    assert frame_b is not None
    scorer = ScoreFrameSimilarity()
    raw = scorer.call(left=frame_a, right=frame_b)
    assert raw == similarity
    assert abs(out_seconds - 2.0) >= 0.2
    assert abs(in_seconds - 2.0) >= 0.2
