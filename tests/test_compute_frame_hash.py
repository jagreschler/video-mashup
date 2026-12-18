import cv2

from video_builders import hamming_distance
from video_builders import patterned_frame
from video_mashup.commands.compute_frame_hash import ComputeFrameHash


def fingerprint_of(frame) -> str:
    hasher = ComputeFrameHash()
    return hasher.call(frame=frame)


def test_identical_frames_share_the_same_fingerprint() -> None:
    frame = patterned_frame(kind="checker")
    first = fingerprint_of(frame)
    second = fingerprint_of(frame.copy())
    assert first == second
    assert len(first) == 16
    assert first == first.lower()
    int(first, 16)


def test_resized_frame_stays_near_the_original_fingerprint() -> None:
    original = patterned_frame(kind="circle", width=160, height=120)
    smaller = cv2.resize(original, (64, 48), interpolation=cv2.INTER_AREA)
    original_hash = fingerprint_of(original)
    smaller_hash = fingerprint_of(smaller)
    distance = hamming_distance(left=original_hash, right=smaller_hash)
    assert distance <= 8


def test_visually_distinct_frames_have_distant_fingerprints() -> None:
    checker = fingerprint_of(patterned_frame(kind="checker"))
    circle = fingerprint_of(patterned_frame(kind="circle"))
    stripes = fingerprint_of(patterned_frame(kind="stripes"))
    checker_circle = hamming_distance(left=checker, right=circle)
    checker_stripes = hamming_distance(left=checker, right=stripes)
    circle_stripes = hamming_distance(left=circle, right=stripes)
    assert checker_circle >= 16
    assert checker_stripes >= 16
    assert circle_stripes >= 16
