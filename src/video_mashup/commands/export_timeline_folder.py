from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.queries.find_project_files import FindProjectFiles


class ExportTimelineFolder:
    def call(
        self,
        *,
        folder: str,
        output_dir: str | None,
        fps: int,
        db_path: str | None = None,
        audio_path: str | None = None,
    ) -> tuple[str, ...]:
        finder = FindProjectFiles()
        projects = finder.call(folder=folder)
        destination = None
        if output_dir is not None:
            destination = Path(output_dir).expanduser()
            destination.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        exporter = ExportTimeline()
        for project_path in projects:
            project = Path(project_path)
            stem = project.stem
            if destination is None:
                output = project.with_suffix(".xml")
            else:
                output = destination / f"{stem}.xml"
            exporter.call(
                project_path=project_path,
                output_path=str(output),
                fps=fps,
                name=stem,
                db_path=db_path,
                audio_path=audio_path,
            )
            written.append(str(output))
        return tuple(written)
