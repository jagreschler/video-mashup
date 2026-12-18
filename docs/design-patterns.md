# Design patterns

Folders under `src/video_mashup/` are named for the role of the code in them.

## Command

A command does one job. The class name is a verb, and the method is `call`. Callers pass the inputs as keyword arguments.

- `ComputeFrameHash` hashes one frame. File: `src/video_mashup/commands/compute_frame_hash.py`.
- `SampleVideoFrames` reads one video and fingerprints the sampled frames. File: `src/video_mashup/commands/sample_video_frames.py`.
- `ScanVideos` finds videos, samples each one, and writes the index. File: `src/video_mashup/commands/scan_videos.py`.
- `WriteFrameIndex` writes `frames.json`. File: `src/video_mashup/commands/write_frame_index.py`.

## Query

A query answers a question and leaves the files alone.

- `FindVideoFiles` returns the relative paths of videos under a folder. File: `src/video_mashup/queries/find_video_files.py`.

## Value object

A value object is a small frozen record passed from one command to another. It has no `call`.

- `FrameFingerprint` holds one sample time and its fingerprint. File: `src/video_mashup/value_objects/frame_fingerprint.py`.
- `VideoFrames` holds one video's path, frame rate, duration, and sampled fingerprints. File: `src/video_mashup/value_objects/video_frames.py`.
- `FrameIndex` holds the scanned folder, the sample rate, and every video. File: `src/video_mashup/value_objects/frame_index.py`.

## Entry point

An entry point is the command-line program. It reads the arguments and calls the command that does the work.

- `cli.py` builds the parser and dispatches `scan`. File: `src/video_mashup/entry_points/cli.py`.
- `scan_subcommand.py` checks the folder and `--fps`, then calls `ScanVideos`. File: `src/video_mashup/entry_points/scan_subcommand.py`.
