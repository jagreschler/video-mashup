import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from scan_helpers import write_two_scene_video
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore


def clip(*, path: Path, width: int = 64, height: int = 48) -> None:
    write_solid_video(path=path, kind="checker", frame_count=80, fps=10.0, width=width, height=height)


def scan(*, folder: Path, db_path: Path) -> None:
    scan_folder(folder=folder, db_path=db_path)


def song(*, path: Path, db_path: Path) -> None:
    write_two_scene_video(path=path, first="checker", second="stripes")
    saved = run_cli(["scan-song", str(path), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr


def names(*, path: Path) -> list[str]:
    plan = json.loads(path.read_text())
    found = []
    for shot in plan["shots"]:
        found.append(Path(shot["video_path"]).name)
    return found


def embed(*, db_path: Path) -> None:
    store = FingerprintStore(path=str(db_path))
    embedding = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
    with store:
        connection = store.connection()
        connection.execute("UPDATE frames SET embedding = ?", (embedding,))
