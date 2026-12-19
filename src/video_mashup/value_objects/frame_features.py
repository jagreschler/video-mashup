from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FrameFeatures:
    histogram: np.ndarray
    edges: np.ndarray
