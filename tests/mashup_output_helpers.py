from pathlib import Path


def timestamped_outputs(*, folder: Path, ending: str, extension: str) -> tuple[Path, ...]:
    found: list[Path] = []
    suffix = f"-{ending}.{extension}"
    for path in folder.iterdir():
        name = path.name
        if name.endswith(suffix) is False:
            continue
        if _has_timestamp(name=name) is True:
            found.append(path)
    ordered = sorted(found)
    return tuple(ordered)


def _has_timestamp(*, name: str) -> bool:
    if len(name) < 20:
        return False
    stamp = name[:19]
    parts = stamp.split("-")
    if len(parts) != 6:
        return False
    for part in parts:
        if part.isdigit() is False:
            return False
    if name[19] != "-":
        return False
    return True
