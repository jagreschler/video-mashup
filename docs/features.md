# Features

Scan a folder of videos, sample frames, fingerprint each sampled frame, and store the fingerprints in SQLite. Code: `src/video_mashup/commands/scan_videos.py`, `src/video_mashup/commands/sample_video_frames.py`, `src/video_mashup/commands/compute_frame_hash.py`, `src/video_mashup/queries/find_video_files.py`, `src/video_mashup/queries/default_db_path.py`, `src/video_mashup/repositories/fingerprint_store.py`, `src/video_mashup/repositories/save_video_frames.py`, `src/video_mashup/value_objects/frame_fingerprint.py`, `src/video_mashup/value_objects/video_frames.py`, `src/video_mashup/value_objects/cached_video.py`, `src/video_mashup/value_objects/scan_result.py`, `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`. Test: `tests/test_scan_cli.py`, `tests/test_scan_errors.py`, `tests/test_scan_cache.py`, `tests/test_find_video_files.py`, `tests/test_compute_frame_hash.py`, `tests/video_builders.py`, `tests/db_helpers.py`.

Find video files under a folder, sorted, skipping non-videos and 0-byte files. Code: `src/video_mashup/queries/find_video_files.py`. Test: `tests/test_find_video_files.py`, `tests/test_scan_cli.py`.

Compute a 64-bit perceptual fingerprint for one frame. Code: `src/video_mashup/commands/compute_frame_hash.py`. Test: `tests/test_compute_frame_hash.py`.

Skip re-sampling a video whose path, size, modified time, and sample rate already match the database. Code: `src/video_mashup/commands/scan_videos.py`, `src/video_mashup/repositories/fingerprint_store.py`. Test: `tests/test_scan_cache.py`.

Replace a video's stored frames when the file or `--fps` changes. Code: `src/video_mashup/repositories/save_video_frames.py`. Test: `tests/test_scan_cache.py`.

Read the command line, including `--version`, `--help`, `scan`, `--fps`, `--db`, `candidates`, `--max-distance`, `--top-pairs`, `--top-cuts`, `--report`, `--no-open`, `plan`, `--output`, `--target-length`, `--min-shot`, and `--max-shot`. Code: `src/video_mashup/entry_points/cli.py`, `src/video_mashup/entry_points/scan_subcommand.py`, `src/video_mashup/entry_points/candidates_subcommand.py`, `src/video_mashup/entry_points/plan_subcommand.py`. Test: `tests/test_scan_cli.py`, `tests/test_scan_errors.py`, `tests/test_candidates_cli.py`, `tests/test_plan_cli.py`.

Rank video pairs by distinct match-cut moments and print a plain summary. Code: `src/video_mashup/commands/rank_candidates.py`, `src/video_mashup/queries/find_match_cuts.py`, `src/video_mashup/queries/hamming_distance.py`, `src/video_mashup/queries/deduplicate_match_cuts.py`, `src/video_mashup/queries/rank_candidate_pairs.py`, `src/video_mashup/repositories/fingerprint_store.py`, `src/video_mashup/value_objects/stored_frame.py`, `src/video_mashup/value_objects/match_cut.py`, `src/video_mashup/value_objects/candidate_pair.py`, `src/video_mashup/value_objects/candidates_result.py`, `src/video_mashup/entry_points/candidates_summary.py`. Test: `tests/test_candidates_match.py`, `tests/test_candidates_empty.py`, `tests/scan_helpers.py`.

Write a self-contained HTML preview of the ranked pairs, with side-by-side frame thumbnails. Code: `src/video_mashup/presenters/render_candidates_report.py`, `src/video_mashup/presenters/render_cut_card.py`, `src/video_mashup/commands/read_frame_thumbnail.py`, `src/video_mashup/commands/write_candidates_report.py`, `src/video_mashup/queries/format_timestamp.py`, `src/video_mashup/queries/default_report_path.py`. Test: `tests/test_candidates_html.py`, `tests/test_candidates_empty.py`.

Plan a match-cut mash-up and write an editable JSON project file. Code: `src/video_mashup/commands/plan_mashup.py`, `src/video_mashup/commands/write_project_file.py`, `src/video_mashup/queries/find_plan_videos.py`, `src/video_mashup/queries/find_opening_shot.py`, `src/video_mashup/queries/find_next_cut.py`, `src/video_mashup/queries/build_mashup_shots.py`, `src/video_mashup/queries/group_stored_frames.py`, `src/video_mashup/value_objects/mashup_plan.py`, `src/video_mashup/value_objects/mashup_shot.py`, `src/video_mashup/value_objects/shot_transition.py`, `src/video_mashup/value_objects/planned_cut.py`, `src/video_mashup/entry_points/plan_subcommand.py`. Test: `tests/test_plan_sequence.py`, `tests/test_plan_cli.py`.

On merge to `main`, tag `v<version>` from `pyproject.toml` and publish a GitHub Release. Code: `.github/workflows/release.yml`. Test: none; the workflow runs on `main`.

Run pytest on pull requests into `main`. Code: `.github/workflows/ci.yml`. Test: the suite under `tests/`.
