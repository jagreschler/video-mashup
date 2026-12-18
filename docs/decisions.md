# Decisions

## 2026-12-18 — New repo, src layout, pull requests into main

This work lives in `jagreschler/video-mashup`. Installable code sits in `src/video_mashup/`. There is no `develop` branch. Feature branches start from `main`, and pull requests merge straight into `main`. This first snapshot is version `0.1.0`.

## 2026-12-18 — Folders by design pattern

Code folders are named for the design pattern, not for a product feature. Commands live in `commands/`, read-only lookups live in `queries/`, frozen records live in `value_objects/`, SQLite access lives in `repositories/`, and the command line lives in `entry_points/`. Each class has its own file.

## 2026-12-18 — Scan samples frames and writes fingerprints, with no AI

`video-mashup scan FOLDER` is the first working command. It walks the folder, samples frames with OpenCV, and stores fingerprints in SQLite. No model is called, so a scan spends no AI tokens.

A video is a file whose suffix is `.mp4`, `.mov`, `.mkv`, `.webm`, or `.avi`, ignoring case. The walk is recursive. Paths in the database are resolved absolute paths. A 0-byte file is skipped, because it is not a video OpenCV can read.

`--fps` is the sample rate, not the video's own frame rate. The default is 2.0 frames per second. The scanner reads the video in order and keeps a frame when its time reaches the next sample time. That stays reliable on short synthetic clips, where seeking by timestamp can land on the wrong frame.

## 2026-12-18 — 64-bit DCT perceptual hash as 16 hex characters

A fingerprint has to treat a resized frame as the same picture. The hash shrinks the frame to 32×32 grayscale, runs `cv2.dct`, keeps the top-left 8×8, and sets a bit when that coefficient is above the median. Those 64 bits are written as 16 lowercase hex characters.

The same picture hashes to the same string. A resize stays within a few bits. A checkerboard and a circle land far apart. Hamming distance is the bit count of the XOR of two fingerprints. Later commands can use that distance. This command only stores the fingerprints.

## 2026-12-18 — Fingerprints live in SQLite, with a cache hit on unchanged videos

Jason asked for the same kind of store `image-fingerprint` uses, instead of rewriting a JSON index. `--db PATH` chooses the file. The default is `~/.video-mashup/fingerprints.sqlite3`. Parent folders are created when they are missing.

One scan opens one SQLite connection and closes it when the scan finishes. The `videos` table stores `id`, `path`, `file_size`, `mtime_ns`, `fps`, `duration`, and `sample_fps`. The `frames` table stores `id`, `video_id`, `time`, and `fingerprint`. `video_id` references `videos(id)` with `ON DELETE CASCADE`.

A video is unchanged when its resolved path, size, modified time in nanoseconds, and sample rate already match the stored row. `scan` then skips sampling it and counts it as cached. A new video, a changed file, or a new `--fps` is sampled again. The `videos` row is upserted and that video's `frames` rows are replaced in one transaction.

The summary prints how many videos were scanned, how many were cached, how many frames are stored for the videos in this folder, and the database path. Running `scan` again on unchanged videos leaves those rows as they are.

A missing folder, or `--fps` of 0 or less, prints a short message on stderr and exits 1.

## 2026-12-18 — Release tag matches pyproject.toml

When a pull request merge lands on `main`, the release workflow reads `version` from `pyproject.toml` and tags `v<version>` if that tag is not already on the remote. The GitHub Release notes are the merged pull request body, or the commit message when no pull request is found.
