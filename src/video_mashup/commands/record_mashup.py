from datetime import datetime, timezone
from pathlib import Path

from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.queries.is_still_image import IsStillImage
from video_mashup.repositories.mashup_history import MashupHistory


class RecordMashup:
    def call(self, *, db_path: str, plan) -> None:
        finder = FindMatchedPairs()
        pairs = finder.call(shots=plan.shots, db_path=db_path)
        paths = []
        checker = IsStillImage()
        for shot in plan.shots:
            still = checker.call(path=shot.video_path)
            if still is True:
                continue
            paths.append(shot.video_path)
        history = MashupHistory(path=db_path)
        combo_key = history.combo_key(paths=tuple(paths))
        project_path = str(Path(plan.output_path).expanduser().resolve())
        created_at = datetime.now(timezone.utc).isoformat()
        history.record(
            combo_key=combo_key, video_paths=combo_key, project_path=project_path,
            created_at=created_at, pairs=pairs,
        )
