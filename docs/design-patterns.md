# Design patterns

Folders under `src/video_mashup/` are named for the role of the code in them.

## Command

A command does one job. The class name is a verb, and the method is `call`. Callers pass the inputs as keyword arguments.

- `ComputeFrameHash` hashes one frame. File: `src/video_mashup/commands/compute_frame_hash.py`.
- `SampleVideoFrames` reads one video and fingerprints the sampled frames. File: `src/video_mashup/commands/sample_video_frames.py`.
- `ScanVideos` finds videos, samples new or changed ones, and stores fingerprints. File: `src/video_mashup/commands/scan_videos.py`.

## Query

A query answers a question and leaves the files alone.

- `FindVideoFiles` returns the relative paths of videos under a folder. File: `src/video_mashup/queries/find_video_files.py`.
- `DefaultDbPath` returns `~/.video-mashup/fingerprints.sqlite3`. File: `src/video_mashup/queries/default_db_path.py`.

## Value object

A value object is a small frozen record passed from one command to another. It has no `call`.

- `FrameFingerprint` holds one sample time and its fingerprint. File: `src/video_mashup/value_objects/frame_fingerprint.py`.
- `VideoFrames` holds one video's path, frame rate, duration, and sampled fingerprints. File: `src/video_mashup/value_objects/video_frames.py`.
- `CachedVideo` holds one stored video row. File: `src/video_mashup/value_objects/cached_video.py`.
- `ScanResult` holds how many videos were scanned or cached, the frame count, and the database path. File: `src/video_mashup/value_objects/scan_result.py`.

## Repository

A repository reads and writes the SQLite fingerprint database. Other code asks the repository instead of opening the database itself.

- `FingerprintStore` opens one connection for a scan, creates the `videos` and `frames` tables, and looks up a stored video. File: `src/video_mashup/repositories/fingerprint_store.py`.
- `SaveVideoFrames` upserts one video and replaces that video's frames in a transaction. File: `src/video_mashup/repositories/save_video_frames.py`.

## Entry point

An entry point is the command-line program. It reads the arguments and calls the command that does the work.

- `cli.py` builds the parser and dispatches `scan`. File: `src/video_mashup/entry_points/cli.py`.
- `scan_subcommand.py` checks the folder and `--fps`, then calls `ScanVideos`. File: `src/video_mashup/entry_points/scan_subcommand.py`.
