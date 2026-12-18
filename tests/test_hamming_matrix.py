import numpy as np

from video_mashup.queries.hamming_distance import HammingDistance
from video_mashup.queries.hamming_matrix import HammingMatrix


def _hashes(values: list[int]) -> np.ndarray:
    return np.array(values, dtype=np.uint64)


def test_hamming_matrix_matches_scalar_distance_for_edge_hashes() -> None:
    left_values = [0, 0xFFFFFFFFFFFFFFFF, 0x0123456789ABCDEF]
    right_values = [0, 0xFFFFFFFFFFFFFFFF, 0xFEDCBA9876543210, 0x0123456789ABCDEF]
    matrix = HammingMatrix()
    distances = matrix.call(left=_hashes(left_values), right=_hashes(right_values))
    hasher = HammingDistance()
    for row, left in enumerate(left_values):
        for col, right in enumerate(right_values):
            expected = hasher.call(left=f"{left:016x}", right=f"{right:016x}")
            assert int(distances[row, col]) == expected
    assert int(distances[0, 0]) == 0
    assert int(distances[0, 1]) == 64


def test_hamming_matrix_matches_scalar_distance_for_random_hashes() -> None:
    rng = np.random.default_rng(4)
    left_values = rng.integers(0, 2**64, size=17, dtype=np.uint64)
    right_values = rng.integers(0, 2**64, size=13, dtype=np.uint64)
    matrix = HammingMatrix()
    distances = matrix.call(left=left_values, right=right_values)
    hasher = HammingDistance()
    for row, left in enumerate(left_values):
        for col, right in enumerate(right_values):
            expected = hasher.call(left=f"{int(left):016x}", right=f"{int(right):016x}")
            assert int(distances[row, col]) == expected


def test_hamming_matrix_handles_empty_arrays() -> None:
    matrix = HammingMatrix()
    empty = np.array([], dtype=np.uint64)
    right = _hashes([1, 2, 3])
    left_empty = matrix.call(left=empty, right=right)
    right_empty = matrix.call(left=right, right=empty)
    both_empty = matrix.call(left=empty, right=empty)
    assert left_empty.shape == (0, 3)
    assert right_empty.shape == (3, 0)
    assert both_empty.shape == (0, 0)
