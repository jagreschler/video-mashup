from video_mashup.repositories.fingerprint_store import FingerprintStore

_GROUP_COLUMNS = ("video_group", "group_name")


class RenameGroupRows:
    def call(self, *, store: FingerprintStore, old: str, new: str) -> int:
        connection = store.connection()
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'",
        ).fetchall()
        changed = 0
        for table_row in tables:
            table = table_row[0]
            columns = connection.execute(f"PRAGMA table_info({table})").fetchall()
            for column in columns:
                if column[1] not in _GROUP_COLUMNS:
                    continue
                cursor = connection.execute(
                    f"UPDATE {table} SET {column[1]} = ? WHERE {column[1]} = ?",
                    (new, old),
                )
                changed = changed + int(cursor.rowcount)
        return changed
