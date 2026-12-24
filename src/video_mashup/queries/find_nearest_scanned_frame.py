import sqlite3


class FindNearestScannedFrame:
    def call(self, *, db_path: str, path: str, moment: float) -> float:
        connection = sqlite3.connect(db_path)
        try:
            rows = connection.execute(
                "SELECT frames.time FROM frames JOIN videos ON videos.id = frames.video_id "
                "WHERE videos.path = ? ORDER BY frames.time",
                (path,),
            ).fetchall()
        finally:
            connection.close()
        best_time = float(rows[0][0])
        best_gap = abs(best_time - moment)
        for row in rows:
            frame_time = float(row[0])
            gap = abs(frame_time - moment)
            if gap < best_gap:
                best_time = frame_time
                best_gap = gap
        return best_time
