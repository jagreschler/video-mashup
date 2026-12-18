# Features

Scan a folder of videos, sample frames, fingerprint each sampled frame, and write `frames.json`. Code: `src/video_mashup/commands/scan_videos.py`, `src/video_mashup/commands/sample_video_frames.py`, `src/video_mashup/commands/compute_frame_hash.py`, `src/video_mashup/commands/write_frame_index.py`, `src/video_mashup/queries/find_video_files.py`, `src/video_mashup/value_objects/frame_fingerprint.py`, `src/video_mashup/value_objects/video_frames.py`, `src/video_mashup/value_objects/frame_index.py`, `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`. Test: `tests/test_scan_cli.py`, `tests/test_find_video_files.py`, `tests/test_compute_frame_hash.py`, `tests/video_builders.py`.

Find video files under a folder, sorted, skipping non-videos and 0-byte files. Code: `src/video_mashup/queries/find_video_files.py`. Test: `tests/test_find_video_files.py`, `tests/test_scan_cli.py`.

Compute a 64-bit perceptual fingerprint for one frame. Code: `src/video_mashup/commands/compute_frame_hash.py`. Test: `tests/test_compute_frame_hash.py`.

Read the command line, including `--version`, `--help`, `scan`, `--fps`, and `--output`. Code: `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`. Test: `tests/test_scan_cli.py`.

On merge to `main`, tag `v<version>` from `pyproject.toml` and publish a GitHub Release. Code: `.github/workflows/release.yml`. Test: none; the workflow runs on `main`.

Run pytest on pull requests into `main`. Code: `.github/workflows/ci.yml`. Test: the suite under `tests/`.
