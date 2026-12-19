import re
import subprocess


class DetectSceneCuts:
    def call(self, *, video_path: str, threshold: float) -> tuple[float, ...]:
        command = [
            "ffmpeg", "-i", video_path, "-vf", f"select='gt(scene,{threshold})',showinfo",
            "-f", "null", "-",
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Could not detect scene cuts: {video_path}")
        found = []
        matches = re.finditer(r"pts_time:([0-9.]+)", result.stderr)
        for match in matches:
            found.append(float(match.group(1)))
        return tuple(found)
