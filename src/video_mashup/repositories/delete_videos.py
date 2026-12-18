from video_mashup.repositories.fingerprint_store import FingerprintStore


class DeleteVideos:
    def call(self, *, store: FingerprintStore, video_ids: tuple[int, ...]) -> int:
        if len(video_ids) == 0:
            return 0
        connection = store.connection()
        placeholders = ",".join("?" for _ in video_ids)
        count_query = f"SELECT COUNT(*) FROM frames WHERE video_id IN ({placeholders})"
        row = connection.execute(count_query, video_ids).fetchone()
        removed_frames = 0
        if row is not None:
            removed_frames = int(row[0])
        connection.execute("BEGIN")
        try:
            delete_query = f"DELETE FROM videos WHERE id IN ({placeholders})"
            connection.execute(delete_query, video_ids)
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
        return removed_frames
