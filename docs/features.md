# Features

Scan a folder of videos, sample frames, fingerprint each sampled frame, and store the fingerprints in SQLite. Code: `src/video_mashup/commands/scan_videos.py`, `src/video_mashup/commands/sample_video_frames.py`, `src/video_mashup/commands/compute_frame_hash.py`, `src/video_mashup/queries/find_video_files.py`, `src/video_mashup/queries/default_db_path.py`, `src/video_mashup/repositories/fingerprint_store.py`, `src/video_mashup/repositories/save_video_frames.py`, `src/video_mashup/value_objects/frame_fingerprint.py`, `src/video_mashup/value_objects/video_frames.py`, `src/video_mashup/value_objects/cached_video.py`, `src/video_mashup/value_objects/scan_result.py`, `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`. Test: `tests/test_scan_cli.py`, `tests/test_scan_errors.py`, `tests/test_scan_cache.py`, `tests/test_find_video_files.py`, `tests/test_compute_frame_hash.py`, `tests/video_builders.py`, `tests/db_helpers.py`.

Find video files under a folder, sorted, skipping non-videos and 0-byte files. Code: `src/video_mashup/queries/find_video_files.py`. Test: `tests/test_find_video_files.py`, `tests/test_scan_cli.py`.

Compute a 64-bit perceptual fingerprint for one frame. Code: `src/video_mashup/commands/compute_frame_hash.py`. Test: `tests/test_compute_frame_hash.py`.

Skip re-sampling a video whose path, size, modified time, and sample rate already match the database. Code: `src/video_mashup/commands/scan_videos.py`, `src/video_mashup/repositories/fingerprint_store.py`. Test: `tests/test_scan_cache.py`.

Replace a video's stored frames when the file or `--fps` changes. Code: `src/video_mashup/repositories/save_video_frames.py`. Test: `tests/test_scan_cache.py`.

Read the command line, including `--version`, `--help`, `scan`, `--fps`, and `--db`. Code: `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`. Test: `tests/test_scan_cli.py`, `tests/test_scan_errors.py`.

On merge to `main`, tag `v<version>` from `pyproject.toml` and publish a GitHub Release. Code: `.github/workflows/release.yml`. Test: none; the workflow runs on `main`.

Run pytest on pull requests into `main`. Code: `.github/workflows/ci.yml`. Test: the suite under `tests/`.
