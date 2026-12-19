from pathlib import Path

import cv2

from video_mashup.queries.extract_frame_features import ExtractFrameFeatures
from video_mashup.queries.score_frame_similarity import ScoreFrameSimilarity


class RefineMatchCut:
    def call(
        self,
        *,
        path_a: str,
        path_b: str,
        out_seconds: float,
        in_seconds: float,
        duration_a: float,
        duration_b: float,
        current_in: float,
        min_shot: float,
        max_shot: float,
        remaining: float,
        min_in: float = 0.0,
    ) -> tuple[float, float, float] | None:
        if Path(path_a).is_file() is False or Path(path_b).is_file() is False:
            return None
        window_a = self._window(path=path_a, center=out_seconds, duration=duration_a)
        window_b = self._window(path=path_b, center=in_seconds, duration=duration_b, min_time=min_in)
        if len(window_a) == 0 or len(window_b) == 0:
            return None
        best = self._best(
            window_a=window_a,
            window_b=window_b,
            duration_b=duration_b,
            current_in=current_in,
            min_shot=min_shot,
            max_shot=max_shot,
            remaining=remaining,
            min_in=min_in,
        )
        return best

    def _window(self, *, path: str, center: float, duration: float, min_time: float = 0.0) -> list[tuple[float, object]]:
        capture = cv2.VideoCapture(path)
        frames: list[tuple[float, object]] = []
        extractor = ExtractFrameFeatures()
        try:
            if capture.isOpened() is False:
                return frames
            native_fps = float(capture.get(cv2.CAP_PROP_FPS))
            if native_fps <= 0:
                return frames
            start = center - 0.5
            if start < min_time:
                start = min_time
            if start < 0:
                start = 0.0
            end = center + 0.5
            if end > duration:
                end = duration
            capture.set(cv2.CAP_PROP_POS_MSEC, start * 1000.0)
            seen = 0
            while True:
                milliseconds = float(capture.get(cv2.CAP_PROP_POS_MSEC))
                frame_pos = float(capture.get(cv2.CAP_PROP_POS_FRAMES))
                ok, frame = capture.read()
                if ok is False:
                    break
                time = milliseconds / 1000.0
                if seen > 0 and milliseconds <= 0:
                    time = frame_pos / native_fps
                seen = seen + 1
                if time > end:
                    break
                if time + 0.000001 >= start:
                    features = extractor.call(frame=frame)
                    frames.append((time, features))
            return frames
        finally:
            capture.release()

    def _best(
        self,
        *,
        window_a,
        window_b,
        duration_b: float,
        current_in: float,
        min_shot: float,
        max_shot: float,
        remaining: float,
        min_in: float,
    ) -> tuple[float, float, float] | None:
        scorer = ScoreFrameSimilarity()
        best = None
        window_start = current_in + min_shot
        window_end = current_in + max_shot
        for time_a, frame_a in window_a:
            if time_a + 0.0005 < window_start:
                continue
            if time_a - 0.0005 > window_end:
                continue
            shot = time_a - current_in
            remaining_after = remaining - shot
            needed = min_shot
            if remaining_after < min_shot:
                needed = remaining_after
            if needed < 0:
                needed = 0.0
            for time_b, frame_b in window_b:
                if time_b + 0.0005 < min_in:
                    continue
                leftover = duration_b - time_b
                if leftover + 0.0005 < needed:
                    continue
                score = scorer.score_features(left=frame_a, right=frame_b)
                candidate = (score, -time_a, -time_b)
                if best is None or candidate > best:
                    best = candidate
        if best is None:
            return None
        return -best[1], -best[2], best[0]
