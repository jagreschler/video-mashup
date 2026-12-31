# video-mashup

`video-mashup` scans a folder of videos, samples frames, and stores perceptual fingerprints in a SQLite database. It can then rank which video pairs share match-cut frames and write an HTML preview of those moments. It can also plan a match-cut mash-up and write an editable JSON project file. Export turns that project into a Final Cut Pro 7 XML timeline that Wondershare Filmora imports via File → Import Media → Import Timeline XML. Prune removes cached videos whose files are gone. Embed stores local DINOv2 frame embeddings in the same database. Scanning, ranking, planning, export, and prune do not use AI tokens.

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

`video-mashup scan FOLDER` samples frames from every video under `FOLDER` and stores the fingerprints in SQLite. When a new path is an exact copy of a video already stored, `scan` keeps a separate entry for that path and copies the stored frames and video facts instead of decoding the file again. The scan line reports how many duplicates were copied.

`video-mashup scan-audio FOLDER` finds audio files under `FOLDER` and stores them in SQLite.
For each file it reads the title, artist, and duration, creates a song when that title is new, and links the audio file to that song.
An existing song keeps its cuts, source path, and speaking ranges. Empty artist, duration, or audio path can be filled in.
Hidden files and folders whose names start with `.` are skipped, and a rerun removes old hidden rows.
The scan prints each file as it goes, then reports how many audio files were saved and how many songs were created.
Export matches a song to a scanned file by shared title words, ignoring dates, track numbers, and bitrate tags.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.

`video-mashup scan-song PATH` detects scene cuts in a finished music video and saves the timestamps in SQLite.
`PATH` can be one video file or a folder of videos.
`--name` sets the song name for a single file. The default is the file stem.
`--audio` stores an optional audio path for a single file.
`--threshold 0.35` sets the FFmpeg scene score that counts as a cut. The default is 0.35.
`--min-gap 1.5` drops a cut that is closer than this many seconds to the previous kept cut or to the start. The default is 1.5.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.
`--force` rescans songs that are already saved. Without it, `scan-song` skips those songs.

`video-mashup candidates` ranks video pairs that share match-cut frames and writes an HTML preview of those moments. When stored DINOv2 embeddings are present, it ranks those pairs by cosine similarity and keeps up to 10 strongest distinct cuts per pair. Cached refined cuts replace coarse sample times and blend the refined frame score into that ranking. Visual scoring compares spatial color, edge orientation, and luminance layout so a cut keeps the subject position and camera angle. A pair already used in a saved mash-up shows that mash-up's project or XML path.

`video-mashup plan [VIDEOS...]` builds a match-cut mash-up sequence and writes a JSON project file. If no videos are named, it uses every scanned video in the database. Without `--song`, each source video keeps a forward-only cursor, so a later shot starts at or after the previous out time and never reuses earlier footage. When stored DINOv2 embeddings are present, it picks transitions by cosine similarity, then refines the chosen cuts to nearby native frames unless `--no-refine` is set. If the saved match table is missing, empty, or out of date, `plan` compares the videos, saves those matches, and then plans from the saved cuts. A later `plan` reuses a current table. Refined cuts are cached in SQLite and reused on later `plan` and `candidates` runs. With `--pairs-dir`, it writes one JSON project for each ranked pair. Each saved plan is recorded in SQLite, together with how many times each matched frame pair has been used. A frame pair is one scanned frame from each of two videos. A song plan prefers a high seamless score, then a medium seamless score, then a low seamless score. A high seamless score starts at 0.85. A medium seamless score starts at 0.65 and stays under 0.85. Inside one group, the plan prefers the match that skips the least footage, then the frame pairs that saved mash-ups have used least. A song cut uses a low seamless score only when no opening can finish with a medium or high seamless score. `--min-similarity` still sets the lowest score the usual song search keeps. When a saved refined cut would play, the count is read for the frame pair that would play. Those saved counts only rank a pair. They never block it, and any matching frames between two videos must have unique frame number pairs inside one mash-up only. A later `plan` still skips video combinations that were already used.
`--count` writes that many unique mash-ups and prints each saved mash-up as soon as it is written.
`--output-dir` chooses the folder for those mash-ups. When `--count` is greater than 1 and `--output-dir` is omitted, the folder is `mashups`.
`--song NAME` snaps shot durations to a saved song's cut timestamps. `--song random` picks one saved song. Song planning decodes embeddings once and keeps each video in order: a later shot starts at or after that video's previous out time. After refining, a moved start is kept only when clips of that video that were in order stay in order. When no video has a later cut, every video starts over and then moves forward again. Footage may repeat after that. The search prefers a high seamless score over a medium or low seamless score, then prefers the match that skips the least footage, then prefers the frame pair with the fewest saved uses plus uses so far in that song. When no video already in the mash-up has a high seamless score for the next cut, and a new video does, the song brings that new video in, even when `--max-videos` is already reached. A fresh video is also pulled in when the current set has no cut. A low seamless score that still moves forward is used before any video starts over. A `--song` batch skips the unused embedding pair scan.
`--recap-length SECONDS` adds a recap of about one-second clips after a song mash-up, using footage already shown during the song.
`--photo-folder PATH` adds a folder of photos for short song cuts. Repeat the option to use more than one folder. Photos in subfolders are included.
`--photo-under SECONDS` sets the song-cut length that gets a photo. A cut shorter than this length gets a photo, and a cut at or above it gets video. The default is 4.
`--strategy smooth|variety` chooses how `plan` picks shots. The default is `smooth`. `variety` swaps between two videos, continuing each one where it left off, and brings in a new video when one runs out.

`video-mashup preview PATH` writes a self-contained HTML gallery of planned mash-ups so you can pick which `.xml` to open in Filmora.
`PATH` can be a folder of mash-up `.json` files or one mash-up `.json` file.
Durations in the gallery are shown to one decimal place.
`--output PATH` chooses the HTML file. A folder defaults to `preview.html` inside that folder. A single JSON file defaults to `<stem>-preview.html` beside it.
`--no-open` writes the HTML gallery without opening it in the default browser.

`video-mashup export [PROJECT]` reads a mash-up JSON project and writes a Final Cut Pro 7 XML timeline. The default project is `mashup.json`. `--db` chooses the SQLite file whose mash-up history receives the XML path. A shot whose source is a still image is written as a Filmora still with no clip audio.
If the project JSON has `song_name`, export adds that song's audio track from SQLite. When the project has a recap, the song audio ends where the song ends.
When a song has template cuts, the exported audio is sliced at those cuts, with quiet sections on their own track.
When the song has no saved audio path, export uses a matching file from `scan-audio`.
`--audio PATH` uses that audio file for the song track, even when the project has no `song_name`.

`video-mashup export FOLDER` writes one XML timeline for each `.json` project directly inside FOLDER.

`video-mashup export-review SONG` writes a Filmora XML for reviewing a song's saved cuts against the source music video.
`--output PATH` chooses the XML file to write.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.
`--fps 30` sets the sequence frame rate. The default is 30.
`--template NAME` chooses one saved song template. The default is the first template for that song.

`video-mashup replace-template SONG XML_PATH` replaces every saved template for `SONG` with one master template read from the corrected Filmora XML.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.
`--quiet-track N` chooses the XML audio track whose clips are quiet sections.
`--song-tracks 1,2` chooses the XML audio tracks that hold the song cuts. The default is `1,2`.
`--audio PATH` stores that audio file on the song. When it is omitted, the song keeps its current audio path.

`video-mashup delete-template NAME` deletes one saved song template and leaves the song itself in the library.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.

`video-mashup templates [SONG]` prints saved song template names, one per line. When `SONG` is given, it prints only that song's templates.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.

`video-mashup prune [FOLDER]` removes cached videos, and their stored frames, whose files are no longer on disk. If `FOLDER` is given, only missing videos under that folder are removed.
Prune also deletes a saved mash-up when both its JSON project and XML timeline are gone.
If the JSON project is still on disk and the XML file is gone, prune clears the stored XML path and keeps the mash-up.
A later `plan` can reuse a video combination after prune removes that mash-up.

`video-mashup embed` stores a local DINOv2 embedding for each scanned frame that does not already have one. When a pending video is an exact copy of a stored video that already has embeddings, `embed` copies those embeddings onto frames with the same time instead of running the model again. Frames with no saved embedding to copy still go through the model. The summary line reports how many videos were copied.

`video-mashup matches` saves which videos match which other videos, with both timestamps and the match score, so a later `plan` can reuse those cuts.
A rerun rebuilds the table and drops rows for videos that are gone or were scanned again.
`--min-similarity` and `--max-distance` set the scores kept in the saved table.
`--group NAME` rebuilds that group's matches, including matches with videos outside the group, and leaves other saved matches unchanged.

`video-mashup groups` lists every group and its video count, sorted alphabetically.

`video-mashup groups GROUP` lists that group's video paths, one per line.

`video-mashup rename-group OLD NEW` renames group `OLD` to `NEW` in the SQLite database.

`video-mashup forget PATH` removes matching videos, frames, and cached cuts from SQLite and leaves the video files on disk.

`video-mashup forget --group GROUP` removes that group's videos, frames, and cached cuts from SQLite and leaves the video files on disk.

`video-mashup ui` opens a desktop window for making a mash-up.
The window has three tabs: Music Video, Seamless Video, and Tools.
Related controls sit in titled boxes with a border. Drag the divider between two boxes to make one taller and the other shorter. Inside Song, drag between Songs with templates and All songs. The window opens 520 pixels wide and up to 1100 tall, or shorter when the screen is shorter, and it can be dragged wider, narrower, or taller. A section does not collapse away. Make, Scan, Import, and Link stay under those boxes with the status line.
Tools has four sub-tabs: Scan Videos, Scan Audio, Import Template, and Link Templates.
Music Video lists scanned topics and songs. Choose a topic or one folder inside it, a song, and Landscape or Portrait, then press Make.
Photos is optional. Add Folder… adds a photo folder, Remove Selected drops the highlighted folder, and an empty list makes a video-only mash-up. Photos for cuts under sets the cutoff in seconds, default 4. A cutoff that is not a number greater than 0 shows a warning and makes nothing. If the chosen folders have no photos, Make shows that warning. The window remembers the photo folders, the photo cutoff, and each tab's output folder between launches.
Seamless Video makes a mash-up without a song. Choose a topic or specific videos, a length in seconds, and Landscape or Portrait, then press Make.
Tools can scan a folder of videos. Choose Folder picks the folder. The optional group box lists the groups already in the library and still accepts a new typed name. An empty group means no group. Scan Videos stores fingerprints and refreshes the Music Video and Seamless Video topic lists and the group list.
Tools can scan a folder of audio files. Choose Folder picks the folder, and Scan Audio creates songs, refreshes the Music Video song list, and lists already-scanned top-level folders with their entry counts.
Tools can also import a Filmora XML song template. Choose XML lists the audio tracks, Quiet track picks the track with the quiet sections, Song picks an existing song or New song, Template name is optional and defaults to the song title, and Import Song Template saves the song and refreshes the Music Video song list.
Link Templates shows unlinked templates by default, with a Show already linked checkbox, suggests matching scanned MP3s, links the chosen template to that MP3's song, hides a template once it is linked, and can rename or delete a saved template.
Different dates is off unless you check it. When it is checked and every video of that shape has the same date, the window asks before making anything. Make it anyway continues.
When the chosen videos cannot fill the song, the window says there is not enough content and shows the shorter length. Make the shorter one makes that shorter video.
Cancel closes the question and makes nothing.
Make plans the mash-up and writes the Filmora timeline in the folder where `ui` was started. After Make, the window shows a short message.
`--db PATH` chooses the SQLite file. The default is `~/.video-mashup/fingerprints.sqlite3`.

## Options

`--fps 2.0` sets how many frames to sample each second. The default is 2.0.

`--db PATH` sets the SQLite file to read or write. The default is `~/.video-mashup/fingerprints.sqlite3`.

`--max-distance 10` sets the largest Hamming distance that still counts as a match cut. The default is 10.

`--top-pairs 20` sets how many ranked video pairs to include. The default is 20.

`--pairs-dir FOLDER` writes one `plan` JSON project for each ranked pair into FOLDER.

`--top-cuts 6` sets how many side-by-side cut thumbnails to show for each pair. The default is 6.

`--report PATH` sets the HTML file to write. The default is `~/.video-mashup/candidates.html`.

`--no-open` writes the HTML report without opening it in the default browser.

`--output PATH` sets the JSON project file for `plan`, the XML timeline for `export` or `export-review`, or the HTML gallery for `preview`. The `plan` default is `mashup.json`. The `export` default is the project path with a `.xml` suffix. When `export` is given a folder, `--output` is the directory for the XML files.

`--target-length 30.0` sets the desired mash-up length in seconds. The default is 30.0.

`--min-shot 2.0` sets the shortest shot length in seconds. The default is 2.0.

`--max-shot 5.0` sets the longest shot length in seconds. The default is 5.0.

`--max-videos 8` caps how many distinct source videos a `plan` mash-up may use. The default is 8. A song mash-up can use more than that when a new video has a high seamless score and none of the videos already in the mash-up does.

`--fps 30` sets the `export` or `export-review` sequence frame rate. The default is 30.

`--template NAME` chooses the saved song template that `export-review` writes. The default is the first template for that song.

`--name NAME` sets the sequence name shown in Filmora. The default is the output file stem.

`--name TEXT` keeps only `candidates` and `plan` videos whose filename stem contains TEXT, ignoring case.

`--same-name` keeps only pairs whose filenames share a descriptive word after date and camera noise is removed.

`--different-dates` skips match cuts between videos that share the same calendar date. The default is off. Landscape and portrait videos are checked separately. When all the videos `plan` could use have the same date, `plan` ignores the flag.

`--min-similarity 0.65` sets the lowest cosine or visual score a `candidates` cut or `plan` match cut may keep. The default is 0.65. Color and edge-orientation scores are the averages of the spatial cells. The visual score is `0.7 * weakest + 0.3 * average` of the color, orientation, and layout scores.

`--no-visual-score` keeps hash-only ranking in `candidates` and skips embedding and OpenCV visual scoring.

`--no-refine` keeps the 2 fps hash timestamps and skips frame-level cut refinement.

`--min-visual-score 0.55` rejects a `smooth` match cut whose refined visual seam score is below this value. The default is 0.55.

`--group NAME` tags scanned videos with a topic, limits `candidates`, `plan`, and `embed` to videos in that topic, or selects videos for `forget`.

`--orientation landscape|portrait` keeps `candidates` and `plan` to videos of that orientation.

`--strategy smooth|variety` sets the `plan` shot strategy. `smooth` keeps match-cut planning. `variety` swaps two videos at a time without comparing frames, and each video continues from where it left off.

`--batch-size 32` sets how many frames `embed` sends to DINOv2 at once. The default is 32.

## Glossary

**Perceptual fingerprint** — a 16-character hash of how a frame looks. Frames that look alike get the same or a nearby fingerprint, even after a resize.

**Cached video** — a video whose path, size, modified time, and sample rate already match the database, so `scan` skips sampling it again.

**Match cut** — two frames from different videos whose fingerprints are within `--max-distance` bits of each other.

**Mash-up plan** — a JSON list of shots, each naming a video, an in time, an out time, and the cut that leaves that shot.
