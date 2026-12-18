from video_mashup.value_objects.stored_frame import StoredFrame


class GroupStoredFrames:
    def call(self, *, frames: tuple[StoredFrame, ...]) -> dict[int, list[StoredFrame]]:
        grouped: dict[int, list[StoredFrame]] = {}
        for frame in frames:
            bucket = grouped.get(frame.video_id)
            if bucket is None:
                grouped[frame.video_id] = [frame]
            else:
                bucket.append(frame)
        return grouped
