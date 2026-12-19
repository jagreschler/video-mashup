import sys
import webbrowser
from pathlib import Path

from video_mashup.commands.preview_mashups import PreviewMashups
from video_mashup.queries.find_project_files import FindProjectFiles


def preview_subcommand(*, path: str, output_path: str | None, open_browser: bool) -> None:
    target = Path(path).expanduser()
    if target.exists() is False:
        print(f"Path not found: {path}", file=sys.stderr)
        raise SystemExit(1)
    if target.is_dir() is False and target.suffix.lower() != ".json":
        print(f"Not a mash-up JSON file or folder: {path}", file=sys.stderr)
        raise SystemExit(1)
    if target.is_dir() is True:
        finder = FindProjectFiles()
        projects = finder.call(folder=str(target))
        if len(projects) == 0:
            print(f"No mash-up JSON files found in {path}.")
            return
    chosen_output = output_path
    if chosen_output is None:
        chosen_output = _default_output(target=target)
    previewer = PreviewMashups()
    try:
        count = previewer.call(path=str(target), output_path=chosen_output)
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(f"{count} mash-up(s) -> {chosen_output}")
    if open_browser is True:
        report = Path(chosen_output).expanduser()
        resolved = report.resolve()
        webbrowser.open(resolved.as_uri())


def _default_output(*, target: Path) -> str:
    if target.is_dir() is True:
        report = target / "preview.html"
        return str(report)
    report = target.with_name(f"{target.stem}-preview.html")
    return str(report)
