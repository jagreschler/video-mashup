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

## 2026-12-18 — Candidates ranks match-cut pairs and writes an HTML preview

`video-mashup candidates` reads the fingerprint database and ranks which video pairs are the best mash-up candidates. It compares frames only from different videos, with the lower video id first. Hamming distance is the bit count of the XOR of two 64-bit fingerprints. A pair of frames is a match cut when that distance is at most `--max-distance`. The default is 10.

Nearby matches in the same video pair collapse into one distinct cut. Matches sort by distance, then the two timestamps. A later match is dropped when both of its timestamps sit within 2.0 seconds of a kept match. One long matching shot then counts as one cut, not a stack of adjacent frames.

Pairs rank by the most distinct cuts, then the lowest best distance, then the lowest average distance, then the two paths. `--top-pairs` keeps the top of that list. The command prints a plain ranked summary and writes a self-contained HTML page. The default report path is `~/.video-mashup/candidates.html`. `--no-open` skips the browser. A missing database, a `--max-distance` outside 0–64, or a `--top-pairs` or `--top-cuts` of 0 or less prints a short message on stderr and exits 1.

The HTML page embeds JPEG thumbnails as `data:image/jpeg;base64,...` so the file stands alone. Each thumbnail is at most 320 pixels wide. A video that has moved or been deleted shows a "Video file not found" card, and the rest of the report still renders. Paths and names are HTML-escaped. Running the command again overwrites the same report file.

This snapshot is version `0.2.0`.

## 2026-12-18 — Plan writes an editable mash-up project file

`video-mashup plan` reads the same SQLite fingerprint database that `scan` writes. The default path stays `~/.video-mashup/fingerprints.sqlite3`. Optional positional names select scanned videos by exact path or filename. With no names, every scanned video that has frames is used. Planning needs at least two such videos.

The planner opens on the video that takes part in the strongest cross-video match, starting `--min-shot` seconds before that cut when the timestamp allows it. Each later cut looks in the window from `--min-shot` to `--max-shot` after the current in time. A cut never returns to the same video. Distances at most `--max-distance` are `match` cuts. Ties prefer the less recently used video, then path and timestamp order.

The plan stops when the shots reach `--target-length`, trimming the last shot, or when no further valid cut exists. `--min-shot` must be at least 1.0. `--max-shot` must be at least `--min-shot`. `--target-length` must be greater than 0. The default output is `mashup.json`, written with indent 2 so a person can edit it.

This snapshot is version `0.3.0`.

## 2026-12-18 — Frame matching uses NumPy XOR and a popcount table

`candidates` and `plan` compare tens of thousands of 64-bit fingerprints. Parsing each hex string inside the inner loop made that take minutes. Each query now parses a video's fingerprints to `uint64` once.

`HammingMatrix` XORs two `uint64` arrays and counts bits with a 65,536-entry `uint8` lookup table, four 16-bit lookups per hash. Rows are compared in blocks of 128 so the temporary matrix stays small. `FindMatchCuts`, `FindOpeningShot`, and `FindNextCut` keep the same matches, distances, and tie-breaking as the scalar loop. `HammingDistance` remains for single-pair checks.

This snapshot is version `0.4.0`.

## 2026-12-18 — Export writes a Final Cut Pro 7 timeline for Filmora

`video-mashup export` reads `mashup.json` and writes `xmeml` version 4. Filmora imports that file with File → Import Media → Import Timeline XML. Shot duration always comes from `out_seconds - in_seconds`, so a hand edit of those times wins over a stale `duration_seconds`.

Each unique source video is probed once with OpenCV. A missing or unreadable file falls back to 1920×1080, the sequence frame rate, and the latest out time used for that video. The first shot's resolution becomes the sequence size. Clips sit back-to-back. The first use of a video writes a full `<file>` element, and later shots reference the same file id. `pathurl` is `file://localhost` plus a URL-encoded absolute path.

`--fps` must be greater than 0. A missing project, invalid JSON, empty shots, or `out_seconds` that is not after `in_seconds` prints a short message on stderr and exits 1.

This snapshot is version `0.5.0`.

## 2026-12-18 — Different dates skips same-day match cuts

`--different-dates` on `candidates` and `plan` keeps clips from the same calendar date from matching each other. The date comes from the filename, then the closest parent folder, then the local calendar date of the stored `mtime_ns`. A `YYYY-MM-DD` match must parse as a real date, so values such as `9999-99-99` are ignored. The regex does not use word boundaries, because a name like `2017-01-14_16-31-21.mp4` has `_` right after the date.

`FindVideoDate` is a pure query. Existing databases already store `mtime_ns`, so the flag needs no re-scan. When the flag is on, same-date pairs are skipped before `HammingMatrix` runs. `plan` will not open or cut across a same-date pair. If no cross-date cut remains, planning stops the same way it stops when no further valid cut exists.

This snapshot is version `0.6.0`.

## 2026-12-18 — Prune removes cached videos whose files are gone

`video-mashup prune [FOLDER]` deletes stored videos whose files are no longer on disk, and the frames that belong to them. `--db` uses the same default as `scan`. A missing database prints a short message on stderr and exits 1.

When `FOLDER` is given, it is expanded and resolved. If that path is not an existing directory, prune exits 1 and leaves the database alone, so an unmounted drive or a typo cannot wipe valid entries. Scope uses `Path(video.path).resolve().is_relative_to(folder)`. With no folder, every stored video is in scope.

`FindMissingVideos` returns the in-scope videos whose files are missing. `DeleteVideos` counts those frames, then deletes the video ids in one transaction. `PRAGMA foreign_keys = ON` and `ON DELETE CASCADE` remove the frames. Running prune again removes 0 and leaves the remaining videos and frames as they are.

This snapshot is version `0.7.0`.

## 2026-12-18 — Plan refines match cuts at native frame rate

`scan` still stores 2 fps grayscale hashes, so a cached match can sit up to half a second off the tightest frame, and two angles with similar brightness can fool that hash. `plan` now seeks into each match candidate's source files and scores a ±0.5 second window at native frame rate. Frames are scaled to 160×90. The score multiplies HSV histogram correlation by Sobel edge cosine similarity, both kept in `0.0`–`1.0`.

The planner keeps the window pair with the highest score, preferring the earlier timestamps on a tie, and only among times that still satisfy `--min-shot` and `--max-shot`. A `match` cut whose best score is below `--min-similarity` is rejected and the next hash candidate is tried. The default minimum is 0.65. `--no-refine` keeps the cached hash timestamps. If a source file is missing, that candidate stays on the hash timestamps. Existing databases do not need a re-scan. `mashup.json` keeps the same fields.

This snapshot is version `0.8.0`.

## 2026-12-18 — Videos can be tagged with a topic group

`videos.video_group` stores an optional topic name. The column is nullable, and opening an older database adds it with `ALTER TABLE` when `PRAGMA table_info(videos)` does not list it. Existing rows stay in place, so a cached library does not need a re-scan.

`scan --group NAME` strips the name and rejects an empty value. New or changed videos are sampled and saved with that group, or with `NULL` when `--group` is omitted. An unchanged cached video is not sampled again. If `--group` is given and differs from the stored value, only `video_group` is updated. Omitting `--group` leaves the stored group alone.

`candidates --group NAME` and `plan --group NAME` keep only videos whose group matches, so topics do not mix. `plan` applies that filter before resolving named videos.

This snapshot is version `0.9.0`.

## 2026-12-18 — Candidates scores and ranks match cuts by visual similarity

`candidates` still starts with the fast NumPy hash matcher, then scores a wider pool of hash pairs with `ScoreFrameSimilarity`. The pool keeps up to `max(top_pairs * 3, 60)` hash-ranked pairs and up to `max(top_cuts * 2, 12)` deduplicated cuts per pair, so dropping false color or angle matches still leaves real cuts to fill `--top-pairs`.

Each cut is scored by seeking `cut.time_a` and `cut.time_b` with `cv2.CAP_PROP_POS_MSEC`. Frames are cached per path and timestamp for the run. A cut below `--min-similarity` is dropped. The default is 0.65. A pair with no kept cuts is dropped. Kept cuts sort by similarity descending, then distance ascending, and trim to `--top-cuts`. Kept pairs sort by best similarity descending, then cut count descending, then best distance, then the two paths.

`--no-visual-score` skips OpenCV scoring and keeps the hash-only ranking. If a source video file is missing, that pair keeps its hash cuts with `similarity=None`. Existing databases do not need a re-scan. `--min-similarity` applies to both `candidates` and `plan`.

This snapshot is version `0.10.0`.

## 2026-12-18 — Embed stores local DINOv2 frame embeddings

`video-mashup embed` writes a DINOv2-small embedding for each scanned frame. The model runs locally. Frames are resized to 224×224 with OpenCV, converted from BGR to RGB, scaled to `0`–`1`, and normalized with ImageNet mean and std. The CLS token is L2-normalized and stored as float16 bytes in `frames.embedding`.

Opening a database adds `frames.embedding` when that column is missing. Existing rows stay in place. `embed` only processes frames whose embedding is still `NULL`, so a second run skips finished work. Each video's embeddings are saved in one transaction, keyed by `frames.id`. A missing source file is skipped. An unreadable trailing frame is skipped, and a video with no readable frames counts as skipped. `--group NAME` limits the run to that topic. `--batch-size` must be at least 1. The default is 32.

This snapshot is version `0.11.0`.

## 2026-12-18 — Candidates and plan match with stored DINOv2 embeddings

When at least two selected videos have `frames.embedding` values, `candidates` compares those vectors with cosine similarity instead of dHash. `CosineMatrix` decodes the stored float16 bytes, normalizes each row, and multiplies the two matrices. A cut is kept when its score is at least `--min-similarity`. Nearby cuts collapse to the highest-scoring one. `--no-visual-score` keeps the old hash ranking. If fewer than two videos have embeddings, `candidates` falls back to dHash and the OpenCV visual score.

`plan` uses the same embeddings when at least two chosen videos have them. Opening shots and later cuts follow cosine similarity, `--min-similarity`, `--different-dates`, `--min-shot`, `--max-shot`, `--target-length`, and `--group`. Embedding cuts skip the HSV/Sobel `RefineMatchCut` check, so a high cosine match is not rejected by the old visual threshold. Videos without embeddings still use dHash and optional refinement. Existing databases do not need a re-scan; they only need `embed` to have been run.

This snapshot is version `0.12.0`.

## 2026-12-19 — Candidates and plan can filter by filename

`candidates --name TEXT` and `plan --name TEXT` keep videos whose filename stem contains TEXT, ignoring case. The filter runs with `--group`. If fewer than two videos remain, `candidates` writes an empty report and `plan` asks for at least two videos, the same as `--group`.

`--same-name` keeps a pair only when both filename stems share a descriptive token. `FindFilenameTokens` splits the stem on non-alphanumeric characters, lowercases each token, and drops digits, single-letter tokens, camera and media noise words, and patterns such as `s22` or `1080p`. A stem with no tokens left matches nothing. The pair check applies to dHash matching and DINOv2 embedding matching, and it works with `--different-dates` and `--group`.

This snapshot is version `0.13.0`.

## 2026-12-19 — Plan can write one project per ranked pair

`plan --pairs-dir FOLDER` ranks matching pairs with the same embedding or dHash logic as `candidates`, then writes a two-video JSON project for each pair. `--top-pairs` keeps the best N pairs and must be at least 1. `--group`, `--name`, positional videos, `--max-distance`, `--min-similarity`, `--different-dates`, `--same-name`, `--target-length`, `--min-shot`, `--max-shot`, and `--no-refine` still apply. Each file is named `<stem_a>__<stem_b>.json`. A repeated name in the same batch gets `-2`, `-3`, and so on. Without `--pairs-dir`, `plan` still writes the single `--output` file.

This snapshot is version `0.14.0`.

## 2026-12-19 — Export can write one timeline per project folder

`export FOLDER` finds every `.json` file directly inside FOLDER, sorted by filename, and writes a matching `.xml` timeline for each one. Nested folders are ignored. `--output DIR` creates DIR when needed and writes the XML files there; otherwise each XML sits beside its JSON. Each sequence name is the JSON stem. `--name` is rejected for a folder. An empty folder prints that no mash-up JSON files were found and exits 0. A single `.json` project still exports as before.

This snapshot is version `0.15.0`.

## 2026-12-19 — Refine match cuts from precomputed frame features

`RefineMatchCut` used to keep full-resolution frames and resize both frames on every pair comparison. It now extracts `FrameFeatures` once per window frame: a 160×90 resize, a normalized HSV histogram, and Sobel edge magnitudes. The inner loop compares those features only. `ScoreFrameSimilarity.call` still accepts two raw frames and returns the same score by extracting features first. `plan` refinement keeps the same window checks and the same `(score, -time_a, -time_b)` tie-break.

This snapshot is version `0.16.0`.

## 2026-12-19 — Plan caps videos, keeps only match cuts, and retries openings

`plan --max-videos N` limits a mash-up to N distinct source videos. The default is 8, and N must be at least 2. Once that many videos are already in the sequence, later cuts may only use those videos. Ties still prefer the less recently used allowed video.

Every transition is a `match` cut. If no match exists in the `[min_shot, max_shot]` window, the sequence ends on the current shot for `min(available, max_shot, remaining)` seconds.

The planner tries up to 15 strong opening cuts, ranked by match quality and then by remaining room. It keeps the sequence with the longest duration up to `--target-length`, then the most distinct videos, then the best average match quality. Hash planning simulates those openings without `RefineMatchCut`, then refines only the winning sequence.

This snapshot is version `0.17.0`.

## 2026-12-19 — Match cuts compare spatial position and camera angle

Whole-frame HSV histograms and Sobel magnitude maps could score two shots as similar when the subject sat on the opposite side of the frame or the camera angle differed. `ExtractFrameFeatures` still resizes each frame to 160×90 once and drops the raw frame. It now stores a 4×3 spatial grid of normalized HSV histograms, a 4×3 grid of magnitude-weighted edge-orientation histograms from Sobel `gx`/`gy` and `atan2`, and a 16×9 mean-centered unit-norm luminance layout.

`ScoreFrameSimilarity` scores color as the average cell correlation and orientation as the average cell cosine. Layout stays the layout cosine. The cut score is `0.7 * weakest + 0.3 * average` of those three values, clamped to `0.0`–`1.0`. One noisy corner cell lowers the color average only slightly, while a half-frame color mismatch or one badly misaligned dimension still falls below `0.65`. `RefineMatchCut` and `ScoreCandidateCuts` extract those features once per frame and compare only the stored features. Existing DINOv2 embeddings stay unchanged, so a library does not need to be embedded again.

This snapshot is version `0.18.0`.

## 2026-12-19 — Plan history skips mash-ups that were already saved

`plan` records each written project in the SQLite `mashups` table. `combo_key` is the JSON array of the sorted unique absolute video paths in that mash-up. A later single `plan` skips candidate sequences whose combination is already saved, and `plan --pairs-dir` skips a pair whose two-video combination is already saved. If every candidate combination was already used, `plan` keeps the best sequence so a two-video library can still be planned again.

`export` accepts `--db` and writes the XML path onto the saved row for that project path. A project that was never recorded is left unchanged. `candidates` marks a pair card with "Already used in mash-up" when any saved mash-up contains both videos, and shows the XML path after export or the project path before export.

This snapshot is version `0.19.0`.

## 2026-12-19 — Embedding cuts keep the best match per frame

`FindEmbeddingCuts` used to collect every frame pair at or above the minimum cosine score, then dedupe that full list in Python. On a large embedded library that created tens of millions of cut objects and spent many minutes in the dedupe loop.

The finder now skips a pair in NumPy when the score matrix is empty or its best score is below the minimum. Otherwise it keeps only the best match for each source frame, sorts those matches by descending score, and builds `MatchCut` objects only for cuts that stay at least 2.0 seconds apart on both videos. It stops after `max_cuts` kept cuts, default 10. Per-pair matrix multiply stayed simpler than one BLAS call per source video and still finishes a 538-video library in seconds.

This snapshot is version `0.20.0`.

## 2026-12-19 — Embedding plans refine the chosen cut sequence

Hash plans already refined candidate cuts while searching. Embedding plans skipped that step, so DINOv2 cuts stayed on the coarse sample times.

`PlanMashup` now passes `refine` into `BuildEmbeddingShots`. After the winning shot sequence is chosen, `RefineShotSequence` calls `RefineMatchCut` once per adjacent transition. The 15-opening search stays unrefined so a large embedded library stays fast. `--no-refine` leaves the sampled timestamps. If a video file is missing, refinement returns nothing and the original cut stays. A refined timestamp is applied only when both neighboring shots remain valid.

This snapshot is version `0.21.0`.

## 2026-12-19 — Refined cuts are cached and reused

`RefineShotSequence` decoded both videos again for every plan, even when the same coarse seam had already been refined. The refined timestamps and frame score are now stored in SQLite `refined_cuts`, keyed by both paths and the coarse times rounded to 3 decimals.

On a cache hit, `RefineShotSequence` reuses the stored timestamps and does not open the video files. `FindEmbeddingCuts` looks up the same cache, including the reversed path order, substitutes the refined timestamps, and blends the score as `0.5 * cosine + 0.5 * cached similarity`. Kept cuts are sorted again by that blended score. `plan` and `candidates` load the cache; callers that omit it keep the previous coarse behavior.

This snapshot is version `0.22.0`.

## 2026-12-19 — Plan can write a batch of unique mash-ups

`plan --count N` writes several mash-ups into a folder. `--output-dir` chooses that folder, and a count greater than 1 uses `mashups` when the folder is omitted. Files are named `mashup-01.json`, `mashup-02.json`, and so on, skipping names that already exist so a rerun does not overwrite earlier projects.

Each batch slot plans against the current mash-up history. If the chosen combination was already saved, the batch stops without writing a duplicate JSON or history row. Embedding search computes match cuts once for the batch, and when history already has saved combinations it tries more openings so later mash-ups can still find a fresh combination. `--pairs-dir` cannot be combined with `--count` or `--output-dir`.

This snapshot is version `0.23.0`.

## 2026-12-19 — Prune reconciles mash-up history with files on disk

`prune` already removed cached videos whose files were gone. Saved mash-up rows stayed in SQLite after the JSON or XML was deleted, so `plan` kept skipping those combinations and `candidates` could link to a missing XML.

`PruneMissingMashups` now checks every `mashups` row. If neither `project_path` nor `xml_path` exists on disk, the row is deleted. If the project file exists and the stored XML file does not, `xml_path` is set back to `NULL`. If the XML file exists, the row is kept. Running prune again removes 0 mash-ups. After a deleted mash-up is pruned, a later `plan` can use that video combination again. Folder-scoped video pruning still reconciles the whole mash-up history, because project files are not limited to the video folder.

This snapshot is version `0.24.0`.

## 2026-12-19 — Scan finished music videos for scene cuts

Later mash-up work needs the cut times of a finished song video. `scan-song` runs the local FFmpeg scene filter, keeps cuts inside the video duration, and drops cuts closer than `--min-gap` to the start or to the previous kept cut.

Each song is stored in SQLite `songs`, keyed by name. A rerun updates that row in place. `PATH` may be one file or a folder. `--name` and `--audio` apply only to a single file.

This snapshot is version `0.25.0`.

## 2026-12-19 — Plan can snap shots to a saved song

`plan --song NAME` looks up a song saved by `scan-song`. The query matches an exact name or source path, or every normalized word in the song name. `random` picks one saved song. An ambiguous query lists the matching names.

Song cuts become shot durations from `0.0` through the song duration. A trailing interval shorter than `0.5` seconds merges into the previous shot. Each mash-up shot uses one of those durations, while match-cut selection, combo history, and seam refinement still run. The plan JSON stores `song_name` only when `--song` is used. In a batch, a named song is reused and `random` is chosen again for each mash-up.

This snapshot is version `0.26.0`.

## 2026-12-19 — Scan-song skips saved songs and prints progress

A folder of finished song videos can take a long time, and a rerun used to call FFmpeg again for every file. `scan-song` now skips a song whose name is already in SQLite. `--force` rescans and overwrites that row.

The command prints `Found N video(s) to scan...` before the loop, then one flushed line per video: `[i/N] name — K cuts` or `[i/N] name — skipped`. The last line reports how many songs were saved and skipped.

This snapshot is version `0.27.0`.

## 2026-12-19 — Export can attach a song audio track

A mash-up planned with `--song` stores `song_name` in the JSON. Export looks up that song in SQLite and adds one audio clip from `0` to the sequence duration. The clip uses `audio_path` when the song has one, otherwise `source_path`. `--audio PATH` overrides that file and also works on a mash-up with no song. A project with neither `song_name` nor `--audio` keeps the previous timeline, including the clip audio tracks.

This snapshot is version `0.28.0`.

## 2026-12-19 — Scan audio files and match them to saved songs

`scan-audio FOLDER` walks a folder for `.mp3`, `.m4a`, `.wav`, `.flac`, `.aac`, and `.ogg` files and upserts each path into SQLite `audio_files`. The stored name is the file stem.

Export still prefers `--audio`, then a song's saved `audio_path`. If that path is empty, it looks for one indexed audio file whose normalized words sit inside the song name, or whose name contains every song word. A one-word filename matches only when the word sets are equal. The file with the most shared words wins. A tie, or a missing file on disk, falls through to the song video path.

This snapshot is version `0.29.0`.

## 2026-12-19 — Preview planned mash-ups in an HTML gallery

`preview PATH` reads one mash-up JSON file or every `.json` file directly inside a folder, sorted by filename. It writes a self-contained HTML page with each mash-up name, matching `.xml` filename, optional song name, clip count, duration, source video names, and midpoint thumbnails. A mash-up with more than 12 clips shows 12 evenly spaced thumbnails and notes the full clip count. A missing source video becomes a placeholder box. An empty folder prints a message and writes no HTML. `--no-open` skips the browser, matching `candidates`.

This snapshot is version `0.30.0`.

## 2026-12-19 — Match song titles to real audio filenames

`scan-audio` skips files and folders whose names start with `.`, including AppleDouble `._` files, and deletes those rows on a later run.

Song and audio names drop dates, track numbers, version tags such as `v3`, and noise words such as `edit`, `try`, and `kbps`. Apostrophes are removed so `Don't` matches `dont`. A match needs every cleaned token from one side, or a shared run of at least two tokens. One shared word is not enough unless both cleaned names are that same word. The best file is the longest shared run, then the most shared words, then the fewest extra audio words, then the path.

Preview durations are shown to one decimal place.

This snapshot is version `0.31.0`.

## 2026-12-19 — Keep each source video moving forward

Hash planning and embedding planning keep one cursor per source video, starting at `0.0`. After a shot ends, that video's cursor moves to the shot out time and never moves backward. The next landing in a video uses only frames at or after its cursor, so footage is not reused and the video does not jump backward. A video with no remaining forward footage is left unused. Cut refinement keeps the same floor: a refined in time stays at or after the previous out time of that video. `--song` planning no longer uses this cursor.

This snapshot is version `0.32.0`.

## 2026-12-19 — Speed up song planning and keep videos in use

`--song` planning decodes each video's embeddings once into normalized float32 matrices before it walks openings. Each cut searches every frame that leaves enough footage for the next shot.

The planner stops after at most 25 failed openings. If the current `--max-videos` set has no cut left, the same step retries with the full video list and may pull in a fresh unused video so the song can finish.

This snapshot is version `0.33.0`.

## 2026-12-19 — Skip song pair scans and print batch progress

A batch `plan --song` does not build embedding pairs, because song planning uses `BuildSongShots` and never reads those pairs. Other batch plans still scan pairs once and reuse them.

After each mash-up file is written, `PlanMashupBatch` calls an optional progress callback with the mash-up number, the requested count, and the plan. The `plan` command prints that summary and saved path immediately. It does not print the same lines again at the end of the batch.

This snapshot is version `0.34.0`.

## 2026-12-19 — Plan shots through a strategy factory

`PlanMashup` no longer chooses the shot builder itself. `ShotStrategyFactory` returns one strategy: song match when song durations are present, embedding match when at least two chosen videos have embeddings, and dHash match otherwise. Each strategy stores the inputs it needs and returns the same shot tuple from `call()`. Song mode still sets the plan target length to the sum of the song shot durations.

This snapshot is version `0.35.0`.

## 2026-12-20 — Add a variety shot strategy

`plan --strategy variety` builds shots without comparing embeddings or dHash frames and without cut refinement. Each video starts at `0.0` and only moves forward. Every shot switches to a different video, and `--different-dates` also requires a different calendar date. The planner prefers the least recently used video that still has enough forward footage, stays within `--max-videos`, and pulls in a fresh video when the active set runs dry. `--count` still skips video combinations already saved. `--strategy smooth` keeps the previous song, embedding, and dHash planners. A variety batch does not scan embedding pairs.

This snapshot is version `0.36.0`.

## 2026-12-20 — Add library group and forget commands

`groups` lists each stored group and its video count, and `groups GROUP` lists that group's video paths. `rename-group OLD NEW` updates every SQLite column that stores a group name. `forget` deletes matching videos, frames, and refined cuts from SQLite and leaves the video files on disk. `forget` needs a path, a group, or both, and a rerun with no remaining matches reports zero removed.

This snapshot is version `0.37.0`.

## 2026-12-20 — Keep mash-ups and candidate pairs to one orientation

`scan` stores each video's width and height, swapping them when rotation metadata is 90 or 270 degrees. `candidates` and `plan` fill missing dimensions from the video header without resampling frames. Landscape videos may mix with other landscape videos, and portrait videos may mix with other portrait videos. A candidate pair or mash-up never mixes those orientations. `--orientation landscape|portrait` limits ranking and planning to that orientation.

This snapshot is version `0.38.0`.

## 2026-12-20 — Rank smooth mash-ups by the weakest visual seam

`smooth` planning ranks candidate mash-ups by capped length, then the weakest cut score, then the average cut score, then video count. A full-length mash-up with cleaner seams beats a longer list of weaker cuts. When refinement is on and both video files exist, each step scores the top embedding cuts with `RefineMatchCut`, drops a seam below `--min-visual-score`, and keeps the refined timestamps. The default minimum is 0.55. `--no-refine`, or a missing video file, keeps embedding-only cut choice. Existing databases do not need a re-scan.

This snapshot is version `0.39.0`.

## 2026-12-22 — Save matching cuts for plan to reuse

`refined_cuts` only stores a later native-frame refinement of a cut that planning already chose. It does not record which videos match. `matches` writes a `match_cuts` table with both video paths, both timestamps, the distance, the score, and whether the cut came from embeddings or dHash. It also records each video's stamp and the settings used for that video. A full rerun drops rows for videos that are gone or were scanned again. `matches --group NAME` rebuilds matches that involve that group, including matches with videos outside the group, and leaves other saved matches unchanged. `plan` reuses saved embedding cuts when those videos are current, share one saved setting, and `--min-similarity` is not lower than the saved minimum. If the table is missing or empty, `plan` does the same work as `matches`, saves the cuts, and plans from that table. If some chosen videos are stale, `plan` rebuilds only the matches that involve those videos and keeps the other saved matches. If the chosen videos have mixed saved settings, or `--min-similarity` is lower than the saved minimum, `plan` rebuilds the chosen videos with settings that make the table usable again and leaves unrelated saved matches unchanged. A later `plan` reuses the refreshed table. Hash-only planning still searches frames directly. Existing databases do not need a re-scan.

This snapshot is version `0.40.0`.

## 2026-12-23 — Song plans can end with a recap

`plan --song NAME --recap-length SECONDS` keeps the song shots unchanged, then adds short clips from footage that same mash-up already showed. The recap clips are about one second, stay close to the same length, stay in the order they were shown, spread across the song part, do not repeat each other, and switch videos when the song part makes that possible. The recap length matches the requested length, or all of the song footage when that footage is shorter. A short song shot is used whole or nearly whole. If the song part has less footage than the requested recap, the recap uses what is there. The same inputs give the same recap. `--recap-length` needs `--song` and a value greater than 0, and it cannot be combined with `--pairs-dir`. Export places the recap after the song and ends the song audio where the song ends. A project without a recap, including an older JSON file, still exports with the song audio across the whole timeline.

This snapshot is version `0.41.0`.

## 2026-12-24 — Song planning uses small search classes

The song cut search that lived in one class is split into small classes for allowed videos, the hash cut, the live choice, the fresh choice, the cut choice, and the search settings. The split makes each step easier to read and change. Song plans are unchanged: the same inputs still give the same plan.

This snapshot is version `0.42.0`.

## 2026-12-24 — Song footage may repeat

A `--song` plan may land on footage a video already used. Repeating is allowed on every cut. The planner still keeps `--max-videos`, the minimum match quality, a clip long enough for the shot, and a video not followed by itself. Each cut searches the whole video. It prefers the neighboring pair used least in this song, then the landing whose footage overlaps the fewest earlier shots of that video, then the best match. These counts come from the shots planned so far and are not saved.

This snapshot is version `0.43.0`.

## 2026-12-24 — Saved mash-ups record pair use counts

When a mash-up is saved, SQLite adds one for every matched cut, keyed by the scanned frame each shot ends on and the scanned frame the next shot starts on. A pair is those two frames, one from each video, and either order is the same pair. The mash-up row and those counts are written in one transaction. Variety cuts and recap shots add nothing. The counts stay when matches are rebuilt and when a video is forgotten or pruned. Planning still chooses shots the same way, and a later change will read these counts.

This snapshot is version `0.44.0`.

## 2026-12-24 — Song cuts keep unique frame number pairs

A `--song` cut now chooses by scanned frames. The source frame is the scanned frame nearest the moment the current shot ends, and the earlier frame wins a tie. Any matching frames between two videos must have unique frame number pairs. If that source frame already has a partner in a candidate video, the cut returns to that partner, or skips the video when the partner leaves too little footage. A frame with no partner yet may use only a free frame that matches well enough and leaves room for the next shot. Among the frames left, the planner prefers the frame pair used least in this song, then the two videos with the fewest cuts so far in either order, counting the cut into the current shot, then the landing that overlaps the fewest earlier shots, then the best match, then path and time. The rule is applied to the frames chosen at each cut, and refining can still move a cut to a neighboring frame. Saved `pair_uses` counts, `used_combos`, and opening order are unchanged.

This snapshot is version `0.45.0`.

## 2026-12-24 — Song refining keeps unique frame number pairs

Any matching frames between two videos must have unique frame number pairs. Within one song mash-up, once a frame in one video is matched with a frame in another video, neither of those two frames may be matched with a different frame of the other video. A frame may have one partner in each of several videos. A moment belongs to its nearest scanned frame, the earlier one on a tie.

A saved refined landing is used only when it keeps that rule against the cuts already in the song. After refining and snapping, each shot after the first tries its refined start. The shot end moves with the start, so both the cut into the shot and the cut out of it can change. The refined start stays only when every frame number pair in the song is still unique and the shot still fits in the video. Otherwise that shot keeps its picked start. Song durations and the total length stay the same. Each cut's from time is the shot out time, and its to time is the next shot in time, including when a start is clamped near the end of a video. Plans without a song, the recap, `pair_uses`, `used_combos`, and openings are unchanged.

This snapshot is version `0.46.0`.

## 2026-12-24 — Song search passes one settings object

Song planning already builds one `SongSearchSettings` object. The cut search, saved-cut check, and unique-pair pass now take that object instead of unpacking the videos, grouped frames, embedding index, similarity limit, hash distance, and saved refined cuts into separate arguments. What still differs for each cut stays a separate argument: the current video, the out time, the allowed videos, the needed length, and the shots planned so far. Plans stay the same. Any matching frames between two videos must have unique frame number pairs.

This snapshot is version `0.47.0`.

## 2026-12-24 — Song plans prefer the least used saved frame pairs

A song plan reads the saved `pair_uses` counts once and passes them through planning. At each cut, the first rank is the saved uses of that frame pair plus the uses of that pair so far in this song. The rest of the order is unchanged: the two videos with the fewest cuts so far, then the landing that overlaps the fewest earlier shots, then the best match, then path and time. A frame pair is the same pair in either order, and the stored order stays the one `FindMatchedPairs` already uses when a mash-up is saved.

Saved counts only rank a pair. They never block it, and they are never treated as saved partners. A frame may match a different frame than it did in an earlier mash-up. Any matching frames between two videos must have unique frame number pairs inside one mash-up only. With no saved counts, plans stay the same. Each plan in a batch sees the counts saved by the plans before it. Plans without a song, variety, the recap, `used_combos`, opening order, the `match_cuts` table, and the `matches` command are unchanged.

This snapshot is version `0.48.0`.

## 2026-12-24 — Song plans count the frame pair that would play

Fine-tuning can move a cut to a nearby frame. When a mash-up is saved, the point goes to the frame pair that played. A later song plan used to look up the count of the landing before that move, so the point went to a different pair than the one looked up. The plan then saw a count of 0 and could play the same frame pair again.

When a song cut ranks a landing, it now reads the count of the frame pair that would play. If a saved refined cut for that landing would be kept, the count uses the scanned frame nearest that saved refined time. A saved refined cut is kept only when enough footage remains and the unique frame number pair rule allows it. Otherwise the count uses the landing itself. The held and taken checks, the video count, the overlap, the score, the order of ranks, and the returned landing stay the same. Saved counts still only rank a pair and never block one. `FindSongEmbeddingCut`, `FindSongHashCut`, and `KeepSongSavedCut` share that decision. The both-directions refined-cut cache lookup is shared too. With no saved refined cuts, plans stay the same. The 0.65 limit and the `match_cuts` table are unchanged.

This snapshot is version `0.49.0`.

## 2026-12-24 — Song plans may use a low seamless score

Any frame pair can be used. Each embedding pair has a seamless score, and the low seamless score limit is `0.65` unless `--min-similarity` sets another limit for that plan. A song cut still searches pairs at or above the limit, then the hash match, then a fresh video. Openings are tried as before. A song that finishes that way keeps the same plan.

Only when no opening finishes, the song is walked again. Each cut still takes a pair at or above the limit when one exists. A pair under the limit is used only at a cut where the usual search finds none. Low pairs keep the same order: the match that skips the least footage, then the least-used frame pair, then the two videos cut together least, then least overlap, then best score. Unique frame number pairs inside one mash-up, the room check, `--different-dates`, `--same-name`, and `--max-videos` still hold. Hash-only videos have no 0 to 1 score, and their behavior is unchanged. Plans without a song are unchanged.

This snapshot is version `0.50.0`.

## 2026-12-24 — Song plans prefer a high seamless score

A song cut now ranks embedding pairs by seamless score group before use counts. A high seamless score is `0.85` and up. A medium seamless score is `0.65` up to `0.85`. A low seamless score is under `0.65`. A high pair wins over a medium or low pair even when the high pair has more saved uses. A medium pair wins over a low pair. Inside one group the order is: the match that skips the least footage, then the least-used frame pair, then the two videos cut together least, then least overlap, then best score. The limits are compared as float32, so a score at `0.85` or `0.65` stays in the higher group. Hash-only videos, plans without a song, unique frame number pairs, `--max-videos`, the second walk that allows a low seamless score, and fine-tuning are unchanged. `--min-similarity` still sets the lowest score the usual song search keeps.

This snapshot is version `0.51.0`.

## 2026-12-24 — Scan copies frames from an identical stored video

When `scan` meets a new path whose file is an exact copy of a video already in the database, it does not decode that file again. The new path keeps its own entry, with its own path, mtime, and group. The stored frames and the video facts fps, duration, sample_fps, width, and height are copied, including each frame time and fingerprint. A copy is used only when the path is not already stored and unchanged, a stored video has the same file size and sample rate, that stored file is still on disk with the same size and mtime, and the two files match byte by byte. The filename is ignored. A missing or changed stored file is not used. Two copies in one folder count: the second copies from the first. Copied frames get no embedding. `embed` is unchanged. Cuts between two copies are not blocked. The scan line reports the copied count, and the scanned and cached counts keep their present meaning.

This snapshot is version `0.52.0`.

## 2026-12-24 — Embed copies embeddings from an identical stored video

When `embed` meets a pending video whose file is an exact copy of a stored video that already has embeddings, it copies those embeddings onto frames with the same time and does not run the model for a frame that received a copy. The match uses the same rule as `scan`: same size, same sample rate, stored file unchanged on disk, and bytes equal. Only stored videos that already have at least one embedding are considered, so an identical copy with none cannot hide one that has them. The source may be in any group, even when `--group` limits which videos are pending. Frames with no saved embedding to copy still go through the model. Videos with embeddings are looked up again for each pending video, so two identical copies in one run embed the first and copy the second. A video whose own file is missing is skipped. A video filled entirely by copying does not decode and does not load the model. A fully copied video counts as copied. A partly copied video counts as copied and as embedded, because the model still ran for the remaining frames. Embedded, skipped, and already embedded keep their present meaning. The summary line reports the copied count. A rerun changes nothing.

This snapshot is version `0.53.0`.

## 2026-12-24 — Frames are indexed by video

The `frames` table now has an index named `frames_by_video` on `video_id`. SQLite used to read every frame row whenever the code asked for one video's frames. Opening the database creates the index when it is missing, including databases made before this change. A later open leaves the index and the stored videos, frames, fingerprints, and embeddings as they are. No stored values change.

This snapshot is version `0.54.0`.

## 2026-12-24 — Scan asks SQLite for same-size videos

When `scan` meets a new file, it no longer loads every stored video and compares sizes in Python. SQLite returns only the stored videos with the same file size and a different path, ordered by id. Those videos are then checked the same way as before: same sample rate, stored file unchanged on disk, and bytes equal. An unchanged path is still skipped. An exact copy at another path still gets its own entry with the saved frames copied. A same-size file with different contents is still decoded. `embed` already asked SQLite for same-size videos that have embeddings. The videos column list and the mapping from a row to a stored video now live in one place.

This snapshot is version `0.55.0`.

## 2026-12-24 — Song search keeps each video in order

Inside one song mash-up, a later shot of a video starts at or after the end of that video's previous shot. `FindSongShotUses` reads the planned shots in order and remembers the earliest start each video may use. A shot that starts before that video's earliest start means the videos started over, so every earliest start is cleared and that shot's end becomes the new start. Both cut finders skip a landing before the earliest start. A saved refined time before that start is not played. The search still tries the current set, then a fresh video, then the same searches with a low seamless score, and all of those cuts stay forward. A low forward cut is used before any video starts over. Only when no forward cut exists do the videos start over together. After that, each video moves forward again. A song that could finish before this change still finishes. Cut refinement and the later unique-pair pass are unchanged in this snapshot.

This snapshot is version `0.56.0`.

## 2026-12-24 — Song embedding cuts prefer the soonest match

When two embedding matches are in the same seamless score group, the song picker now takes the match that skips the least footage before it compares pair uses. Footage skipped is the landing time minus that video's earliest allowed start, rounded to 3 decimal places. A video only moves forward, so footage before the chosen landing is not used later. A higher score inside the same group no longer wins over a sooner match. When a less-used frame pair is farther away than a more-used one, the sooner pair wins, even when it has been used more. When two matches skip the same footage, the less-used pair wins. A better score group still wins first. Hash cuts keep their old order.

This snapshot is version `0.57.0`.

## 2026-12-24 — Song refining keeps each video's clips in order

The song picker keeps each video's clips in chronological order until the videos start over. Fine-tuning runs after that pick. A refined start used to stay whenever the shot still fit in the video and the frame number pairs stayed unique. That move could start a clip before the previous clip of the same video ended, or end it after the next clip of that video began. A viewer then saw a moment twice or a small step backward.

`KeepUniqueFramePairs` now asks `SongClipsStayInOrder` before it keeps a refined start. The neighbors are that video's own clips, not the neighboring shots in the mash-up. When those two clips were in order before the move, a start that makes them overlap or go out of order is rejected and the clip keeps its picked start. The comparison uses the 0.0005 tolerance and the clips as they stand at that step, including refined starts already kept. Clips that were not in order because the videos started over do not limit each other. A refined start that stays between those neighbors is still kept.

This snapshot is version `0.58.0`.

## 2026-12-24 — Song cuts bring in a new video for a high score

In a song mash-up, when none of the videos already in the mash-up has a high seamless score for the next cut, and a new video does, the planner brings in the new video. It does not settle for a medium score from a current video. A current video with a high score still wins over a new video with a high score. When no high score exists, the usual search stays the same: videos already in the mash-up first, then a fresh video, including the hash fallback.

`WalkSongOpenings` asks `FindSongHighChoice` before that usual search. The high search uses embeddings only. Its minimum score is the larger of the plan's minimum and the high seamless score limit. It keeps unique frame pairs, clip order, enough footage, `--different-dates`, and `--same-name`. A start-over is still tried only when nothing works without one. A song mash-up can use more videos than `--max-videos` when a new video has a high score. Plans without a song are unchanged.

This snapshot is version `0.59.0`.

## 2026-12-24 — Variety plans swap two videos

`plan --strategy variety` swaps between two videos. A shot plays the video that played just before the current one when that video still has enough footage for the next cut, and that video continues from where it left off. When that video has run out, the next video is chosen as before: a new video while the plan is under `--max-videos`, then the least recently used video with footage left, then a new video. `--different-dates`, `used_combos`, the starting video, `--max-videos`, and `--strategy smooth` stay the same. The choice lives in `FindVarietyVideo`.

This snapshot is version `0.60.0`.

## 2026-12-24 — A local page shows topics and songs

The command line has many commands and long options. `video-mashup ui` starts a small page on this computer so topics and songs can be read without those commands. The page is read-only. It uses Python's standard library `http.server`, so the install needs no new package and no JavaScript. The server listens only on `127.0.0.1`, and a request whose Host header is not this computer is refused, so another website cannot read the file names through the browser.

This snapshot is version `0.61.0`.

## 2026-12-24 — The local page can make a song mash-up

The page can choose a topic, a song, and Landscape or Portrait, then make the same variety mash-up as `plan` and `export`. It calls those commands' classes, writes the next free numbered files in the folder where `ui` was started, and refuses a POST whose Origin is not this page. After Make, the same form shows a short message. A request the page cannot read returns 400 and a plain sentence. One mash-up runs at a time.

This snapshot is version `0.62.0`.

## 2026-12-24 — The local page can pick a folder inside a topic

The page can choose a whole topic or one folder inside it, then a song. A folder means that folder and everything below it. The folder list comes from videos already in the database. Make with a folder plans only that topic's videos whose paths sit in that folder, comparing path parts. An unknown folder returns 400 and writes nothing.

This snapshot is version `0.63.0`.

## 2026-12-24 — The local page can leave different dates off

The page has a Different dates checkbox, unchecked when the page loads. Unchecked, Make plans with different dates off, the same as `plan` without `--different-dates`. Checked, videos from the same date never play back to back. A missing field means off. Any other value returns 400 and writes nothing.

This snapshot is version `0.64.0`.

## 2026-12-24 — Saved match pairs keep the date filter after the shape split

`FindSavedMatchCuts` returns every current saved pair. `PlanOrientationShots` drops same-date pairs after it narrows those pairs to one shape. `--different-dates` still skips same-date cuts, and a missing saved table is still `None` while a table with no kept pairs is an empty tuple.

This snapshot is version `0.65.0`.

## 2026-12-25 — Plan ignores different dates when a shape has one date

When `--different-dates` is on and every video `plan` could use for one shape shares one calendar date, `plan` and the page's Make button plan that shape as if the setting were off. Two or more dates keep the setting as before. Landscape and portrait are decided separately.

This snapshot is version `0.66.0`.

## 2026-12-25 — The page warns when Different dates cannot do anything

When Different dates is checked and every video the page could use for the chosen shape has the same date, Make shows a warning and writes nothing. Make it anyway makes the mash-up. Cancel goes back to the main page. Two or more dates, an unchecked box, or fewer than two videos of that shape keep the earlier behavior.

This snapshot is version `0.67.0`.

## 2026-12-25 — Cancel keeps the song, shape and dates box

On the date warning page, Cancel goes back to the main page with the song, the shape and the Different dates box still picked. No topic or folder is picked. A missing or bad value in the address falls back to the plain default for that field. Nothing is made or saved.

This snapshot is version `0.68.0`.

## 2026-12-25 — One page shell for the local pages

The main page and the date warning page share one doctype, head, style, heading and closing tags. The shared style is the main page style plus the warning page link color. The page content is unchanged.

This snapshot is version `0.69.0`.

## 2026-12-25 — A variety plan can stop when footage runs out

When a variety song plan cannot fill the song but at least one clip fits, planning raises that there is not enough content for a full video. The error keeps the shorter plan. `allow_shorter` can return the longest of those plans, ending on a whole song cut. A full plan still wins, including across landscape and portrait. The page warning is a later change.

This snapshot is version `0.70.0`.

## 2026-12-25 — Warning pages share one form

The date warning page builds only its sentence. A shared warning presenter writes the message, the form that posts the same choices again, the button, and the Cancel link. The page looks and works the same. A later warning can use the same form.

This snapshot is version `0.71.0`.

## 2026-12-25 — The page warns when the song cannot be filled

When Make cannot fill the song but at least one clip fits, the page shows that there is not enough content and the shorter length. Nothing is written. Make the shorter one makes that shorter video. Cancel keeps the song, the shape and the Different dates box. If Different dates also needs a warning, that warning comes first, and the shorter form keeps Make it anyway. When not one clip fits, the old error line stays.

This snapshot is version `0.72.0`.

## 2026-12-25 — A desktop window can make a mash-up

A compact desktop window shows the topics, folders and songs, and Make writes the same project and timeline as the page. Different dates and too little footage ask in a dialog before anything is written. The browser page stays until a later change.

This snapshot is version `0.73.0`.

## 2026-12-26 — Scan audio creates songs and links files

`scan-audio` reads each audio file's title, artist, and duration with `ffprobe`. When no song has that title, it inserts a song with empty cuts and links the audio file to the new song. An existing song keeps its cuts, source path, and speaking ranges. Empty artist, duration, or audio path can be filled from the file. A missing tag, or a failed `ffprobe`, falls back to the file stem, a blank artist, and duration `0`.

This snapshot is version `0.85.0`.

## 2026-12-26 — Desktop window uses workflow tabs

The desktop window has three tabs: Music Video, Seamless Video, and Tools. Music Video keeps the song mash-up choices. Seamless Video is a placeholder for mash-ups without a song. Tools can scan a folder of audio files, show progress, and refresh the Music Video song list when new songs are added.

This snapshot is version `0.86.0`.

## 2026-12-26 — Tools can import a Filmora song template

The Tools tab can choose a Filmora XML file, list its audio tracks, and import the template. The quiet track is the track whose clips are quiet sections, or none. The import saves the song, template, cuts, and audio link, then refreshes the Music Video song list.

This snapshot is version `0.87.0`.

## 2026-12-26 — Seamless Video tab makes a mash-up without a song

The Seamless Video tab chooses a topic or specific videos, a target length in seconds, Landscape or Portrait, and Different dates. Make plans a smooth mash-up with no song and writes the next numbered project and Filmora timeline. A topic names the files after that topic. A custom video list names them `seamless`. Different dates and too little footage ask in a dialog before anything is written.

This snapshot is version `0.88.0`.

## 2026-12-26 — Import Song Template can link to an existing song

Import Song Template can pick an existing song or create a new one. Choosing an existing song fills the title and artist and keeps that song's artist and audio path when the import leaves them empty. Template name is optional and defaults to the song title. Scan Audio refreshes the Song list on the Tools tab.

This snapshot is version `0.89.0`.

## 2026-12-26 — Scan audio counts linked songs in one query

After `scan-audio` saves files, it counts distinct non-null `audio_files.song_id` values in one SQLite query. Each scanned file is already linked to its song, so the count does not reopen the database and match filenames once per song. That filename match stats every audio file on disk and froze the window after the last song.

This snapshot is version `0.90.0`.

## 2026-12-26 — Song list highlights songs that have a template

The Music Video song list paints a light green row for each song group linked to a `song_templates` row. Songs with no template keep the default row colors. The green background and dark green text stay readable in light and dark window themes.

This snapshot is version `0.91.0`.

## 2026-12-26 — Song template count is a counter column

Each song stores `song_template_count`. Saving a template publishes `SongTemplateCreated`, and deleting a template publishes `SongTemplateDeleted`. `RefreshSongTemplateCountHandler` recounts that song's templates and writes the count. The song list reads the counter and does not join `song_templates`. An older database without the column gains it and backfills the count from existing templates.

This snapshot is version `0.92.0`.

## 2026-12-26 — Mash-up window can grow wider

`MashupWindow` opens at 520 pixels wide and uses `setMinimumWidth(520)` so the window can be dragged wider. `setFixedWidth(520)` locked the width and blocked that resize.

This snapshot is version `0.93.0`.

## 2026-12-26 — Import Song Template searches existing songs

Import Song Template searches saved songs in a short results list instead of loading every song into a dropdown. Title and artist fields show only when New song is checked. A large match list shows the first 50 songs and asks the user to type to narrow.

This snapshot is version `0.94.0`.

## 2026-12-26 — Song lists grow with the window

The Music Video song table and the Tools song results list keep a minimum height and grow when the window is dragged taller. When New song is checked, Import Song Template keeps the title, artist, template name, and import button grouped at the top.

This snapshot is version `0.95.0`.

## 2026-12-26 — Preview files shows video thumbnails

Preview files opens a resizable thumbnail grid. Each item shows the filename, keeps the full path as a tooltip, and starts with a dark placeholder. `ReadVideoThumbnail` reads a frame near one second, or the start when the clip is shorter, and the dialog loads those thumbnails in small timer batches.

This snapshot is version `0.96.0`.

## 2026-12-26 — Scan audio skips unchanged files

`ScanAudio` stores each audio file's `file_size` and `mtime_ns`. A later scan skips `ffprobe` and SQLite writes when those values still match and the row already has a song. Legacy rows with a song and empty stats are skipped too, then backfilled in one transaction without probing again.

This snapshot is version `0.97.0`.

## 2026-12-26 — Music Video and Seamless Video can choose an output folder

Both make tabs show the resolved output folder and a Choose Folder button. Make writes the next project and Filmora timeline into the folder currently shown.

This snapshot is version `0.98.0`.

## 2026-12-26 — Window shows a status bar and runs long work in the background

`MashupWindow` has a bottom status bar with a label and a progress bar. Make and Scan Audio run on a background thread, report progress on the main thread, and leave the window responsive. Match-cut computation, planning, and export each report a short status line.

This snapshot is version `0.99.0`.

## 2026-12-26 — Shape radios stay exclusive and Seamless Video uses length presets

Each `ShapeChoice` keeps Landscape and Portrait in its own exclusive button group, so the two make tabs never share a radio selection. Seamless Video sets the target length with `30s`, `60s`, `90s`, and `120s` buttons plus an editable seconds box that has no tiny up and down arrows.

This snapshot is version `0.100.0`.

## 2026-12-26 — Song plans read cuts from song templates

`MakeMashup`, `PlanMashupBatch`, and `plan` read shot lengths from `song_templates` and `song_cuts`. `ScanSong` saves those template rows after it saves the song. `BackfillSongTemplates` copies cuts from a legacy `songs` row that has no template yet, and a second run leaves existing templates unchanged. `songs.cuts_json` and `songs.speaking_json` stay in place.

This snapshot is version `0.101.0`.

## 2026-12-26 — Song cuts live only in song templates

`songs` no longer stores `cuts_json` or `speaking_json`. Opening `SongLibrary` on an older database copies each song that has no template yet and has non-empty legacy JSON into `song_templates` and `song_cuts`, sets `song_template_count` to 1, and drops those two columns. A second open finds the columns already gone and leaves the templates unchanged. `ScanSong` and `ImportSongXml` keep writing templates. `FindSongDurations` reads shot lengths from those templates.

This snapshot is version `0.102.0`.

## 2026-12-26 — Music Video lists songs with templates above the full song list

`SongPicker` shows a `TemplatedSongsSection` above the searchable song table. The section lists only groups whose `has_template` flag is true, which already comes from `songs.song_template_count`. Choosing a row there selects that song and clears the main table. Choosing a row in the main table clears the templates section. Reloading song groups refreshes both lists, so an imported template appears in the templates section at once.

This snapshot is version `0.103.0`.

## 2026-12-26 — Make writes timestamped mash-up filenames

`FindNextMashupPath` names each Music Video and Seamless Video project with a local timestamp plus the topic, artist, and song name. Missing parts are left out, a repeated artist prefix is stripped from the song name, and unsafe characters become hyphens. The old `-01` suffix is gone. A seamless make with no topic uses `seamless` as the topic part.

This snapshot is version `0.104.0`.

## 2026-12-26 — Song XML import ignores video clips and their linked audio

`FindVideoLinkedAudio` counts video `clipitem` elements in a song XML and collects the audio clip ids linked to those video clips. `ReadSongXml` and `ListSongXmlTracks` skip those linked audio clips, so a Filmora export of `sunset.xml` with video on Video Track 1 does not double the song. `ListSongXmlTracks` also omits an audio track whose remaining clip count is zero, and keeps each remaining track's real number. `SongTemplate` and `ImportSongXml` report `ignored_video_clips`. Choosing an XML with video clips warns in Import Song Template, and a finished import repeats that warning.

This snapshot is version `0.106.0`.

## 2026-12-26 — Export a song review XML with the source video and sliced cuts

`export-review` writes a Filmora XML for one saved song. Video Track 1 holds the full source music video, such as `clip_a.mp4`, so each cut can be checked against the original picture. Audio clips follow the saved template segments. Quiet segments go on Audio Track 1 and the other cuts go on Audio Track 2. When the template has no quiet segments, every cut goes on Audio Track 1. Those audio clips are not linked to the video clip, so a later Filmora export can be read back as corrected song cuts. The audio file is the song's linked audio when one is saved, otherwise the source video.

This snapshot is version `0.107.0`.

## 2026-12-26 — Replace a song's templates with one master XML

`replace-template` reads a corrected Filmora XML and saves it as the only template for an existing song, named after the song. Older templates for that song are deleted first, so a rerun still leaves `song_template_count` at 1. The song keeps its original video `source_path`, such as `clip_a.mp4`, and its artist. Video clips and video-linked audio in the corrected XML are ignored.

This snapshot is version `0.108.0`.

## 2026-12-26 — Delete a bad song template from the command line

`delete-template` is Step 3 of the song-cut review workflow. It wires `DeleteSongTemplate` to the CLI so one saved template can be removed by name. The song row stays, other templates for that song stay, and `SongTemplateDeleted` refreshes `songs.song_template_count`. A missing name prints `Template not found` and exits 1.

This snapshot is version `0.109.0`.

## 2026-12-26 — List saved song templates from the command line

`templates` prints saved song template names, one per line and sorted by name. `templates SONG` prints only that song's templates. The names can be copied into `delete-template` or `export-review --template`. An empty library prints `No song templates found.` A missing song prints `Song not found` and exits 1.

This snapshot is version `0.110.0`.

## 2026-12-26 — Slice exported mash-up XML audio at song template cuts

When `export` writes a mash-up for a song that has template cuts, the song audio is sliced at those cuts. Quiet cuts go on their own audio track, separate from the main song cuts, matching `export-review`. Track 1 stays the video clips' audio. Sliced clips stop at the song portion when the mash-up is shorter or has a recap. A songless mash-up with `--audio` still writes one uncut song clip.

This snapshot is version `0.111.0`.

## 2026-12-26 — Match and link song templates to scanned MP3s

`FindAudioMatchesForTemplate` suggests scanned MP3s for a template name by shared words, ignoring dates, version tokens, and noise words such as `edit` and `mp3`. A search string filters every scanned MP3 by case-insensitive words in the name or path. `LinkSongTemplateToAudio` moves the template onto the MP3's `songs` row, refreshes `song_template_count` on both songs through `SongTemplateDeleted` and `SongTemplateCreated`, and deletes the old MP4-only song when no templates or audio files remain on it.

This snapshot is version `0.112.0`.

## 2026-12-26 — Split Tools into sub-tabs and link templates to MP3s

The Tools tab has three sub-tabs: Scan Audio, Import Template, and Link Templates. Link Templates lists saved templates, shows the song and audio file currently linked to the selected template, suggests matching scanned MP3s, and can search every scanned MP3. Linking moves the template onto the chosen MP3's song row and refreshes the song lists.

This snapshot is version `0.113.0`.

## 2026-12-26 — Rename and delete templates from Link Templates

Link Templates can rename the selected song template or delete it after a confirmation. Rename rejects an empty or duplicate name. Delete uses `DeleteSongTemplate`, so `songs.song_template_count` updates through `SongTemplateDeleted`.

This snapshot is version `0.114.0`.

## 2026-12-26 — List scanned top-level audio folders

Scan Audio records each scanned folder and lists the top-level folders with their entry counts. Nested recorded folders collapse into the parent. Audio files scanned before this list still appear, grouped by their shared folder.

This snapshot is version `0.115.0`.

## 2026-12-27 — Hide already-linked templates in Link Templates

Link Templates lists only unlinked templates by default: templates whose song has no audio file, or whose audio path is not an audio suffix such as `.mp3`. A Show already linked checkbox reveals linked templates so they can still be renamed or deleted. Linking a template to an MP3 hides it from the default list.

This snapshot is version `0.116.0`.

## 2026-12-27 — Set song audio path when linking a template

`LinkSongTemplateToAudio` always sets `songs.audio_path` to the chosen scanned audio file, even when the template and the audio row already share a `song_id`. That replaces a leftover video path such as `.mp4`, so Link Templates can hide the template after it is linked.

This snapshot is version `0.117.0`.

## 2026-12-27 — Scan videos from the Tools tab

Tools has a Scan Videos sub-tab. It scans a folder of videos with an optional group name, reports live progress in the status bar, and refreshes the Music Video and Seamless Video topic lists. `ScanVideos` accepts an optional progress callback so the desktop scan can report each video.

This snapshot is version `0.118.0`.

## 2026-12-27 — Desktop window title includes the current version

The desktop window title is `Video Mash-up` followed by the current version in parentheses, such as `Video Mash-up (v0.119.0)`.

This snapshot is version `0.119.0`.

## 2026-12-27 — Live progress during shot planning and cut refinement

Make reports live progress while `BuildEmbeddingShots` tries each opening and while `RefineShotSequence` refines each cut, so the desktop status bar keeps moving after `Planning shots...`.

This snapshot is version `0.120.0`.

## 2026-12-27 — Cap seamless openings and stop refining early

Embedding planning tries at most 25 openings, scores at most 3 seam candidates per shot, and stops refining more candidates once a visual score reaches 0.85. It also stops walking openings after an unused full-length plan whose weakest seam is at least 0.85, or after 5 unused full-length plans.

This snapshot is version `0.121.0`.

## 2026-12-27 — Rename Shape label to Orientation

Music Video and Seamless Video label the Landscape and Portrait radios as Orientation. The Different dates warning says every video of that orientation has the same date.

This snapshot is version `0.122.0`.

## 2026-12-27 — Seamless mash-ups default to 4–8 second shots

Seamless Video plans shots from 4 to 8 seconds so each scene has time to register before the cut. Music Video and the CLI `plan` defaults stay at 2 to 5 seconds.

This snapshot is version `0.123.0`.

## 2026-12-29 — Export writes still-image shots for Filmora

Export can write a shot whose source is a `.jpg`, `.jpeg`, `.png`, or `.webp` still. The image file has duration 0 and no audio media. The image clip uses Filmora's virtual duration and in-point, spans the cut on the timeline, and gets no clip-audio item. Later shots keep their timeline positions.

This snapshot is version `0.124.0`.

## 2026-12-29 — Song plans can fill short cuts with photos

When one or more photo folders are given, a music-video plan uses a photo for every song cut shorter than the cutoff and video for every cut at or above it. The default cutoff is 4.0 seconds. Photos come from the folders and their subfolders, ignore Landscape and Portrait, and are picked at random with no repeats until every photo has been used once. Video planning and refining run on the long cuts only, then the photo shots are placed in song order. Seamless mash-ups and recap clips stay video.

This snapshot is version `0.125.0`.

## 2026-12-29 — Filmora XML presenters share text, rate, and timecode helpers

The Final Cut Pro 7 presenters write clip text, frame rate, and timecode through one shared helper. Generated XML stays the same.

This snapshot is version `0.126.0`.

## 2026-12-29 — Music Video can fill short cuts with photos

Music Video can add one or more photo folders, including their subfolders, and a cutoff for short song cuts. The default cutoff is 4 seconds. An empty photo list keeps today's video-only make. A cutoff that is not a number greater than 0 shows a warning and makes nothing. When the chosen folders have no photos, Make shows that warning.

This snapshot is version `0.127.0`.

## 2026-12-29 — Desktop tabs group controls in titled sections

Music Video, Seamless Video, and each Tools sub-tab draw related controls inside a titled box with a border. Make, Scan, Import, and Link stay under the boxes with the status line. Different dates sits with Sources. The Orientation title is shown once. The choices and what Make does stay the same.

This snapshot is version `0.128.0`.

## 2026-12-29 — Desktop sections can be resized

Music Video, Seamless Video, and each Tools sub-tab stack their titled boxes in a vertical splitter. Dragging a divider makes one box taller and its neighbor shorter, and a box cannot be dragged away. Song keeps Songs with templates and All songs on their own divider. The window opens at 520 by the smaller of 1100 and the screen height, and the song lists grow when the window or the Song box gets taller. Make, Scan, Import, and Link stay under the splitter.

This snapshot is version `0.129.0`.

## 2026-12-30 — Music Video make helpers became a presenter and a tab method

The Music Video helper functions became `FormatMusicVideoMade` and a tab method that asks before a shorter video. The tab calls `MakeMashup` directly.

This snapshot is version `0.129.0`.

## 2026-12-30 — Scan Videos lists existing groups

The Scan Videos group box is an editable list of the groups already stored in the library, sorted by name. A new name can still be typed, and an empty box still means no group. The list refreshes after a scan and when the topic lists refresh. Group storage is unchanged.

This snapshot is version `0.130.0`.

## 2026-12-31 — Desktop UI remembers photo and output settings

The desktop window saves the Music Video photo folders, the photo cutoff, and each make tab's output folder in Qt `QSettings`. Those values are per-user app settings, not mash-up data, so they stay out of SQLite. A missing saved output folder falls back to the launch default, and an invalid saved cutoff falls back to 4.

This snapshot is version `0.131.0`.

## 2026-12-18 — Release tag matches pyproject.toml

When a pull request merge lands on `main`, the release workflow reads `version` from `pyproject.toml` and tags `v<version>` if that tag is not already on the remote. The GitHub Release notes are the merged pull request body, or the commit message when no pull request is found.
