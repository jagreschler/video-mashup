import sqlite3


class FindNearestScannedFrame:
    def call(self, *, db_path: str, moments) -> tuple:
        connection = sqlite3.connect(db_path)
        times_by_path = {}
        try:
            for requested in moments:
                path = requested[0]
                known = path in times_by_path
                if known is False:
                    times_by_path[path] = self._times(connection=connection, path=path)
        finally:
            connection.close()
        nearest = []
        for path, moment in moments:
            chosen = self._nearest(times=times_by_path[path], moment=moment)
            nearest.append(chosen)
        return tuple(nearest)

    def _times(self, *, connection, path: str):
        rows = connection.execute(
            "SELECT frames.time FROM frames JOIN videos ON videos.id = frames.video_id "
            "WHERE videos.path = ? ORDER BY frames.time",
            (path,),
        ).fetchall()
        times = []
        for row in rows:
            times.append(float(row[0]))
        return tuple(times)

    def _nearest(self, *, times, moment: float) -> float:
        best_time = times[0]
        best_gap = abs(best_time - moment)
        for frame_time in times:
            gap = abs(frame_time - moment)
            if gap < best_gap:
                best_time = frame_time
                best_gap = gap
        return best_time
