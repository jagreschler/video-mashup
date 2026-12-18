# video-mashup

`video-mashup` scans a folder of videos, samples frames, and stores perceptual fingerprints in a SQLite database. Later steps can use those fingerprints to build a mash-up. Scanning does not use AI tokens.

## Install or update

```bash
pipx install --force "git+https://github.com/jagreschler/video-mashup.git@main"
```

## Setup for development

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Commands

`video-mashup --version` prints the installed version.

`video-mashup --help` prints the commands and options.

`video-mashup scan FOLDER` samples frames from every video under `FOLDER` and stores the fingerprints in SQLite.

## Options

`--fps 2.0` sets how many frames to sample each second. The default is 2.0.

`--db PATH` sets the SQLite file to write. The default is `~/.video-mashup/fingerprints.sqlite3`.

## Glossary

**Perceptual fingerprint** — a 16-character hash of how a frame looks. Frames that look alike get the same or a nearby fingerprint, even after a resize.

**Cached video** — a video whose path, size, modified time, and sample rate already match the database, so `scan` skips sampling it again.
