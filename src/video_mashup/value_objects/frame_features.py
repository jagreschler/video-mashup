from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FrameFeatures:
    colors: np.ndarray
    orientations: np.ndarray
    layout: np.ndarray
