from pathlib import Path

from video_mashup.repositories.mashup_history import MashupHistory


class PruneMissingMashups:
    def call(self, *, db_path: str) -> int:
        history = MashupHistory(path=db_path)
        saved = history.list_all()
        removed = 0
        for mashup in saved:
            project_exists = Path(mashup.project_path).is_file()
            xml_exists = False
            if mashup.xml_path is not None:
                xml_file = Path(mashup.xml_path)
                xml_exists = xml_file.is_file()
            if project_exists is False and xml_exists is False:
                history.delete(mashup_id=mashup.id)
                removed = removed + 1
                continue
            if project_exists is True and mashup.xml_path is not None and xml_exists is False:
                history.clear_xml(mashup_id=mashup.id)
        return removed
