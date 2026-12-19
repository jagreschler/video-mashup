from video_mashup.value_objects.project_shot import ProjectShot


class FindPreviewClips:
    def call(self, *, shots: tuple[ProjectShot, ...], limit: int = 12) -> tuple[int, ...]:
        count = len(shots)
        if count <= limit:
            indexes = []
            for index in range(count):
                indexes.append(index)
            return tuple(indexes)
        chosen: list[int] = []
        last = count - 1
        span = limit - 1
        for step in range(limit):
            index = int(round(step * last / span))
            if len(chosen) == 0 or chosen[-1] != index:
                chosen.append(index)
        return tuple(chosen)
