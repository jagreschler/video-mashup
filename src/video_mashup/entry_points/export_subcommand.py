import sys
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.export_timeline_folder import ExportTimelineFolder
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.value_objects.export_result import ExportResult


def export_subcommand(
    *,
    project_path: str | None,
    output_path: str | None,
    fps: int,
    name: str | None,
    db_path: str | None = None,
    audio_path: str | None = None,
) -> None:
    chosen_project = project_path
    if chosen_project is None:
        chosen_project = "mashup.json"
    project = Path(chosen_project).expanduser()
    if fps <= 0:
        print("--fps must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    if project.is_dir() is True:
        if name is not None:
            print("--name cannot be used when exporting a folder", file=sys.stderr)
            raise SystemExit(1)
        exporter = ExportTimelineFolder()
        try:
            written = exporter.call(
                folder=str(project), output_dir=output_path, fps=fps, db_path=chosen_db, audio_path=audio_path,
            )
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        print(_folder_summary(count=len(written), folder=str(project), output_dir=output_path))
        return
    chosen_output = output_path
    if chosen_output is None:
        output = project.with_suffix(".xml")
        chosen_output = str(output)
    chosen_name = name
    if chosen_name is None:
        output_file = Path(chosen_output)
        chosen_name = output_file.stem
    exporter = ExportTimeline()
    try:
        result = exporter.call(
            project_path=str(project),
            output_path=chosen_output,
            fps=fps,
            name=chosen_name,
            db_path=chosen_db,
            audio_path=audio_path,
        )
    except (RuntimeError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(_summary(result=result))


def _folder_summary(*, count: int, folder: str, output_dir: str | None) -> str:
    if count == 0:
        return f"No mash-up JSON files found in {folder}."
    destination = folder
    if output_dir is not None:
        destination = str(Path(output_dir).expanduser())
    noun = "XML timelines"
    if count == 1:
        noun = "XML timeline"
    return f"{count} {noun} exported to {destination}"


def _summary(*, result: ExportResult) -> str:
    return (
        f"{result.shot_count} shots, {result.duration_seconds:.3f} seconds, "
        f"{result.duration_frames} frames, {result.fps} fps\n"
        f"Saved {result.output_path}"
    )
