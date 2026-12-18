import sys
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.value_objects.export_result import ExportResult


def export_subcommand(
    *,
    project_path: str | None,
    output_path: str | None,
    fps: int,
    name: str | None,
) -> None:
    chosen_project = project_path
    if chosen_project is None:
        chosen_project = "mashup.json"
    project = Path(chosen_project).expanduser()
    chosen_output = output_path
    if chosen_output is None:
        output = project.with_suffix(".xml")
        chosen_output = str(output)
    if fps <= 0:
        print("--fps must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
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
        )
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(_summary(result=result))


def _summary(*, result: ExportResult) -> str:
    return (
        f"{result.shot_count} shots, {result.duration_seconds:.3f} seconds, "
        f"{result.duration_frames} frames, {result.fps} fps\n"
        f"Saved {result.output_path}"
    )
