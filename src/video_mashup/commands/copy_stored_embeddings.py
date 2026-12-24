from video_mashup.repositories.frame_embeddings import FrameEmbeddings


class CopyStoredEmbeddings:
    def call(
        self,
        *,
        repository: FrameEmbeddings,
        source_id: int,
        frames: tuple[tuple[int, float], ...],
    ) -> tuple[tuple[tuple[int, float], ...], int]:
        stored = repository.embeddings_for(video_id=source_id)
        by_time: dict[float, bytes] = {}
        for time, payload in stored:
            by_time[time] = payload
        copied: list[tuple[int, bytes]] = []
        remaining: list[tuple[int, float]] = []
        for frame_id, time in frames:
            if time in by_time:
                copied.append((frame_id, by_time[time]))
            else:
                remaining.append((frame_id, time))
        if len(copied) > 0:
            repository.save(embeddings=tuple(copied))
        return tuple(remaining), len(copied)
