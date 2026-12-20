from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.rename_group_rows import RenameGroupRows


class RenameGroup:
    def call(self, *, db_path: str, old: str, new: str) -> int:
        old_name = old.strip()
        new_name = new.strip()
        if old_name == "" or new_name == "":
            raise ValueError("OLD and NEW must not be empty")
        if old_name == new_name:
            return 0
        store = FingerprintStore(path=db_path)
        with store:
            renamer = RenameGroupRows()
            return renamer.call(store=store, old=old_name, new=new_name)
