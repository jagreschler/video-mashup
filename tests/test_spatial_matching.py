from pathlib import Path

import numpy as np

from video_builders import write_video
from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.queries.score_frame_similarity import ScoreFrameSimilarity
from video_mashup.value_objects.frame_features import FrameFeatures


def _split_colors(*, left: tuple[int, int, int], right: tuple[int, int, int]) -> np.ndarray:
    frame = np.zeros((90, 160, 3), dtype=np.uint8)
    frame[:, :80] = left
    frame[:, 80:] = right
    return frame


def _stripes(*, horizontal: bool) -> np.ndarray:
    frame = np.full((90, 160, 3), 25, dtype=np.uint8)
    if horizontal is True:
        for y in range(0, 90, 6):
            frame[y : y + 3, 20:140] = (200, 200, 200)
        return frame
    for x in range(20, 140, 6):
        frame[10:80, x : x + 3] = (200, 200, 200)
    return frame


def test_spatial_score_prefers_aligned_regions_and_angles() -> None:
    scorer = ScoreFrameSimilarity()
    aligned = _split_colors(left=(0, 0, 220), right=(220, 0, 0))
    swapped = _split_colors(left=(220, 0, 0), right=(0, 0, 220))
    same_regions = scorer.call(left=aligned, right=aligned)
    flipped_regions = scorer.call(left=aligned, right=swapped)
    assert same_regions > flipped_regions
    assert flipped_regions < 0.65
    horizontal = _stripes(horizontal=True)
    vertical = _stripes(horizontal=False)
    same_angle = scorer.call(left=horizontal, right=horizontal)
    rotated_angle = scorer.call(left=horizontal, right=vertical)
    assert same_angle > rotated_angle
    assert rotated_angle < 0.65


def _unit_features(*, color_bin: int, angle_bin: int, layout_index: int) -> FrameFeatures:
    colors = np.zeros((12, 8, 8), dtype=np.float32)
    colors[:, color_bin, 0] = 1.0
    orientations = np.zeros((12, 8), dtype=np.float32)
    orientations[:, angle_bin] = 1.0
    layout = np.zeros(144, dtype=np.float32)
    layout[layout_index] = 1.0
    return FrameFeatures(colors=colors, orientations=orientations, layout=layout)


def test_combined_score_keeps_strong_match_and_drops_one_mismatch() -> None:
    scorer = ScoreFrameSimilarity()
    matched = _unit_features(color_bin=0, angle_bin=0, layout_index=0)
    strong = scorer.score_features(left=matched, right=matched)
    assert strong >= 0.65
    color_miss = _unit_features(color_bin=3, angle_bin=0, layout_index=0)
    angle_miss = _unit_features(color_bin=0, angle_bin=3, layout_index=0)
    layout_miss = _unit_features(color_bin=0, angle_bin=0, layout_index=7)
    assert scorer.score_features(left=matched, right=color_miss) < 0.65
    assert scorer.score_features(left=matched, right=angle_miss) < 0.65
    assert scorer.score_features(left=matched, right=layout_miss) < 0.65


def test_one_mismatched_corner_cell_does_not_zero_the_frame() -> None:
    scorer = ScoreFrameSimilarity()
    matched = _unit_features(color_bin=0, angle_bin=0, layout_index=0)
    colors = matched.colors.copy()
    colors[0] = 0.0
    colors[0, 3, 0] = 1.0
    noisy = FrameFeatures(colors=colors, orientations=matched.orientations, layout=matched.layout)
    score = scorer.score_features(left=matched, right=noisy)
    assert score >= 0.65


def test_refine_selects_spatially_aligned_frame(tmp_path: Path) -> None:
    aligned = _split_colors(left=(0, 0, 220), right=(220, 0, 0))
    swapped = _split_colors(left=(220, 0, 0), right=(0, 0, 220))
    path_a = tmp_path / "beach.mp4"
    path_b = tmp_path / "city.mp4"
    frames_a = [aligned] * 80
    frames_b = []
    for index in range(80):
        time = index / 20.0
        if time + 0.000001 >= 2.4:
            frames_b.append(aligned)
        else:
            frames_b.append(swapped)
    write_video(path=path_a, frames=frames_a, fps=20.0)
    write_video(path=path_b, frames=frames_b, fps=20.0)
    refined = RefineMatchCut().call(
        path_a=str(path_a), path_b=str(path_b), out_seconds=2.0, in_seconds=2.0,
        duration_a=4.0, duration_b=4.0, current_in=0.0, min_shot=1.0, max_shot=5.0, remaining=8.0,
    )
    assert refined is not None
    out_seconds, in_seconds, similarity = refined
    assert in_seconds + 0.000001 >= 2.35
    assert similarity >= 0.65
    assert abs(out_seconds - 2.0) < 0.6
