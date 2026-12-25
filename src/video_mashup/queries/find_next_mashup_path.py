from pathlib import Path


class FindNextMashupPath:
    def call(self, *, folder: str, song_name: str) -> str:
        safe_name = Path(song_name).name
        if safe_name == "" or safe_name == "." or safe_name == "..":
            raise ValueError("Song name cannot be used as a file name")
        base = Path(folder)
        for number in range(1, 100):
            stem = f"{safe_name}-{number:02d}"
            json_path = base / f"{stem}.json"
            xml_path = base / f"{stem}.xml"
            if json_path.exists() is False and xml_path.exists() is False:
                return str(json_path)
        raise RuntimeError("No free mash-up file name")
