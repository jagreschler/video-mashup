import json
from pathlib import Path

from video_mashup.value_objects.mashup_plan import MashupPlan
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class WriteProjectFile:
    def call(self, *, plan: MashupPlan) -> None:
        output = Path(plan.output_path).expanduser()
        parent = output.parent
        parent.mkdir(parents=True, exist_ok=True)
        payload = self._payload(plan=plan)
        text = json.dumps(payload, indent=2)
        output.write_text(text + "\n")

    def _payload(self, *, plan: MashupPlan) -> dict:
        shots = []
        recap_start = len(plan.shots) - plan.recap_shot_count
        for index, shot in enumerate(plan.shots):
            written = self._shot(shot=shot)
            if plan.recap_shot_count > 0 and index >= recap_start:
                written["recap"] = True
            shots.append(written)
        payload = {
            "version": 1,
            "settings": {
                "target_length_seconds": plan.target_length_seconds,
                "min_shot_seconds": plan.min_shot_seconds,
                "max_shot_seconds": plan.max_shot_seconds,
                "max_distance": plan.max_distance,
            },
            "total_duration_seconds": plan.total_duration_seconds,
            "shots": shots,
        }
        if plan.song_name is not None:
            payload["song_name"] = plan.song_name
        return payload

    def _shot(self, *, shot: MashupShot) -> dict:
        transition = None
        if shot.transition_out is not None:
            transition = self._transition(transition=shot.transition_out)
        return {
            "index": shot.index,
            "video_path": shot.video_path,
            "in_seconds": shot.in_seconds,
            "out_seconds": shot.out_seconds,
            "duration_seconds": shot.duration_seconds,
            "transition_out": transition,
        }

    def _transition(self, *, transition: ShotTransition) -> dict:
        return {
            "type": transition.type,
            "distance": transition.distance,
            "from_seconds": transition.from_seconds,
            "to_seconds": transition.to_seconds,
        }
