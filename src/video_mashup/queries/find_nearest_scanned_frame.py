import sqlite3

from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime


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
        finder = FindNearestFrameTime()
        for path, moment in moments:
            chosen = finder.call(times=times_by_path[path], moment=moment)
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
