from video_mashup.repositories.song_template_store import SongTemplateStore


class RenameSongTemplate:
    def call(self, *, db_path: str, old_name: str, new_name: str) -> None:
        cleaned = new_name.strip()
        if cleaned == "":
            raise ValueError("Template name cannot be empty.")
        store = SongTemplateStore(path=db_path)
        existing = store.find(name=old_name)
        if existing is None:
            raise ValueError(f"Song template not found: {old_name}")
        if old_name == cleaned:
            return
        conflict = store.find(name=cleaned)
        if conflict is not None:
            raise ValueError(f"Song template already exists: {cleaned}")
        store.rename(old_name=old_name, new_name=cleaned)
