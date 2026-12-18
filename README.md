# video-mashup

`video-mashup` scans a folder of videos, samples frames, and writes a JSON index of perceptual fingerprints. Later steps can use that index to build a mash-up. Scanning does not use AI tokens.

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

`video-mashup scan FOLDER` samples frames from every video under `FOLDER` and writes `frames.json`.

## Options

`--fps 2.0` sets how many frames to sample each second. The default is 2.0.

`--output frames.json` sets the JSON file to write. The default is `frames.json`.

## Glossary

**Perceptual fingerprint** — a 16-character hash of how a frame looks. Frames that look alike get the same or a nearby fingerprint, even after a resize.
