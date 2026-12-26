from pathlib import Path

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.value_objects.song_cuts import SongCuts


class ImportSongXmlFolder:
    def call(self, *, folder: str, db_path: str) -> tuple[SongCuts, ...]:
        root = Path(folder)
        if root.exists() is False:
            raise FileNotFoundError(folder)
        paths = self._xml_paths(root=root)
        importer = ImportSongXml()
        saved = []
        for path in paths:
            song = importer.call(xml_path=path, db_path=db_path)
            saved.append(song)
        return tuple(saved)

    def _xml_paths(self, *, root: Path) -> tuple[str, ...]:
        found = []
        for path in root.iterdir():
            if path.is_file() is False:
                continue
            if path.suffix != ".xml":
                continue
            found.append(str(path))
        found.sort()
        return tuple(found)
