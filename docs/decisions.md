# Decisions

## 2026-12-18 — New repo, src layout, pull requests into main

This work lives in `jagreschler/video-mashup`. Installable code sits in `src/video_mashup/`. There is no `develop` branch. Feature branches start from `main`, and pull requests merge straight into `main`. This first snapshot is version `0.1.0`.

## 2026-12-18 — Folders by design pattern

Code folders are named for the design pattern, not for a product feature. Commands live in `commands/`, read-only lookups live in `queries/`, frozen records live in `value_objects/`, and the command line lives in `entry_points/`. Each class has its own file.

## 2026-12-18 — Scan samples frames and writes fingerprints, with no AI

`video-mashup scan FOLDER` is the first working command. It walks the folder, samples frames with OpenCV, and writes `frames.json`. No model is called, so a scan spends no AI tokens.

A video is a file whose suffix is `.mp4`, `.mov`, `.mkv`, `.webm`, or `.avi`, ignoring case. The walk is recursive. Paths in the index are relative to `FOLDER` and sorted. A 0-byte file is skipped, because it is not a video OpenCV can read.

`--fps` is the sample rate, not the video's own frame rate. The default is 2.0 frames per second. The scanner reads the video in order and keeps a frame when its time reaches the next sample time. That stays reliable on short synthetic clips, where seeking by timestamp can land on the wrong frame.

## 2026-12-18 — 64-bit DCT perceptual hash as 16 hex characters

A fingerprint has to treat a resized frame as the same picture. The hash shrinks the frame to 32×32 grayscale, runs `cv2.dct`, keeps the top-left 8×8, and sets a bit when that coefficient is above the median. Those 64 bits are written as 16 lowercase hex characters.

The same picture hashes to the same string. A resize stays within a few bits. A checkerboard and a circle land far apart. Hamming distance is the bit count of the XOR of two fingerprints. Later commands can use that distance. This command only stores the fingerprints.

## 2026-12-18 — frames.json is rewritten in place

The index is JSON with `folder`, `sample_fps`, and `videos`. Each video stores `path`, `fps`, `duration`, and `frames` with `time` and `fingerprint`. The file is indented so a person can read it. Running `scan` again overwrites the same path with the same content when the videos have not changed.

A missing folder, or `--fps` of 0 or less, prints a short message on stderr and exits 1.

## 2026-12-18 — Release tag matches pyproject.toml

When a pull request merge lands on `main`, the release workflow reads `version` from `pyproject.toml` and tags `v<version>` if that tag is not already on the remote. The GitHub Release notes are the merged pull request body, or the commit message when no pull request is found.
