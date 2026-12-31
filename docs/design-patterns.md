# Design patterns

Folders under `src/video_mashup/` are named for the role of the code in them.

## Command

A command does one job. The class name is a verb, and the method is `call`. Callers pass the inputs as keyword arguments.

- `ComputeFrameHash` hashes one frame. File: `src/video_mashup/commands/compute_frame_hash.py`.
- `SampleVideoFrames` reads one video and fingerprints the sampled frames. File: `src/video_mashup/commands/sample_video_frames.py`.
- `ScanVideos` finds videos, samples new or changed ones, and stores fingerprints. A new path that matches an identical stored video copies that video's frames instead of sampling again. An optional progress callback reports each video. File: `src/video_mashup/commands/scan_videos.py`.
- `CopyStoredVideo` writes a new video row and copies the stored frames and video facts from an identical stored video. File: `src/video_mashup/commands/copy_stored_video.py`.
- `ReadVideoDimensions` reads width and height from a video header and swaps them when rotation metadata is 90 or 270 degrees. File: `src/video_mashup/commands/read_video_dimensions.py`.
- `BackfillVideoDimensions` fills missing stored width and height from video headers without resampling frames. File: `src/video_mashup/commands/backfill_video_dimensions.py`.
- `RankLoadedCandidates` ranks match-cut pairs inside each orientation group. File: `src/video_mashup/commands/rank_loaded_candidates.py`.
- `PlanOrientationShots` builds mash-up shots from videos that share one orientation. A full plan wins over a shorter one. When `allow_shorter` is on and no full plan exists, it returns the longest shorter plan. File: `src/video_mashup/commands/plan_orientation_shots.py`.
- `DetectSceneCuts` runs the FFmpeg scene filter and returns cut timestamps. File: `src/video_mashup/commands/detect_scene_cuts.py`.
- `ScanSong` detects scene cuts for one video or a folder, skips songs already saved unless forced, saves each song, and writes the cuts as a song template. File: `src/video_mashup/commands/scan_song.py`.
- `SaveSongCutTemplate` turns one song's cuts and speaking ranges into template segments, saves them, and publishes `SongTemplateCreated`. File: `src/video_mashup/commands/save_song_cut_template.py`.
- `ScanAudio` finds audio files under a folder, reads each file's metadata, creates missing songs, links each audio file to its song, records the scanned folder, and counts songs that have a linked audio file. File: `src/video_mashup/commands/scan_audio.py`.
- `RankCandidates` reads stored fingerprints, ranks match-cut pairs, and writes the HTML report. File: `src/video_mashup/commands/rank_candidates.py`.
- `ScoreCandidateCuts` seeks candidate frames and scores each cut with visual similarity. File: `src/video_mashup/commands/score_candidate_cuts.py`.
- `ReadFrameThumbnail` extracts one frame, resizes it, and returns a JPEG data URI. File: `src/video_mashup/commands/read_frame_thumbnail.py`.
- `ReadVideoThumbnail` reads one representative video frame and returns JPEG bytes. File: `src/video_mashup/commands/read_video_thumbnail.py`.
- `WriteCandidatesReport` writes the HTML file, creating parent folders when needed. File: `src/video_mashup/commands/write_candidates_report.py`.
- `PlanMashup` reads stored fingerprints, builds a shot sequence, and writes the JSON project. After a song plan, it can append a recap. When photo folders are given, it fills short song cuts with photos after video planning. A saved plan is recorded by `RecordMashup`. File: `src/video_mashup/commands/plan_mashup.py`.
- `PlanPairMashups` ranks matching pairs and writes one two-video JSON project for each pair. File: `src/video_mashup/commands/plan_pair_mashups.py`.
- `PlanMashupBatch` writes sequential mash-up JSON files into a folder and stops when no unused video combination remains. A `--song` batch skips the embedding pair scan. Each saved mash-up is recorded by `RecordMashup`. An optional progress callback reports each saved mash-up. File: `src/video_mashup/commands/plan_mashup_batch.py`.
- `RecordMashup` records one saved mash-up and the matched frame pairs from its shots. File: `src/video_mashup/commands/record_mashup.py`.
- `WriteProjectFile` writes the pretty-printed mash-up JSON, creating parent folders when needed. File: `src/video_mashup/commands/write_project_file.py`.
- `ProbeVideoMetadata` reads width, height, fps, and duration for each source video or still image. File: `src/video_mashup/commands/probe_video_metadata.py`.
- `PreviewMashups` reads planned mash-up JSON files and writes the HTML gallery. File: `src/video_mashup/commands/preview_mashups.py`.
- `ExportTimeline` reads a project, probes videos, and writes the XML timeline. File: `src/video_mashup/commands/export_timeline.py`.
- `ExportTimelineFolder` exports every JSON project in a folder as its own XML timeline. File: `src/video_mashup/commands/export_timeline_folder.py`.
- `ExportSongReviewXml` loads a saved song and template, then writes a Filmora review XML with the source video and sliced audio cuts. File: `src/video_mashup/commands/export_song_review_xml.py`.
- `WriteTimelineXml` writes the XML file, creating parent folders when needed. File: `src/video_mashup/commands/write_timeline_xml.py`.
- `PruneMissingVideos` finds missing cached videos and deletes them from the database. File: `src/video_mashup/commands/prune_missing_videos.py`.
- `RenameGroup` renames one video group in SQLite. File: `src/video_mashup/commands/rename_group.py`.
- `ForgetVideos` removes matching videos, frames, and refined cuts from SQLite and leaves the files on disk. File: `src/video_mashup/commands/forget_videos.py`.
- `SaveMatchCuts` compares videos and replaces the saved match-cut table, printing progress for each pair. File: `src/video_mashup/commands/save_match_cuts.py`.
- `EnsureMatchCuts` fills and saves a missing, stale, or mixed match-cut table before `plan` reuses it. File: `src/video_mashup/commands/ensure_match_cuts.py`.
- `OpenDesktopUi` loads the desktop choices and opens the mash-up window. File: `src/video_mashup/commands/open_desktop_ui.py`.
- `MakeMashup` checks the topic, folder, and song, plans one variety song mash-up, and returns the export result. File: `src/video_mashup/commands/make_mashup.py`.
- `MakeSeamlessMashup` checks the topic or videos, plans one smooth mash-up with no song, and returns the export result. File: `src/video_mashup/commands/make_seamless_mashup.py`.
- `ImportSongXml` reads one song XML with a chosen speaking track and saves its cuts, speaking ranges, artist, linked audio path, and song template. An existing song keeps its artist when the import artist is empty, and keeps its audio path when the import has none. The template name defaults to the song title. After the template is saved, it publishes `SongTemplateCreated`. File: `src/video_mashup/commands/import_song_xml.py`.
- `ReplaceSongMasterTemplate` reads a corrected song XML, deletes that song's existing templates, and saves one master template named after the song. The song keeps its video source path and artist. File: `src/video_mashup/commands/replace_song_master_template.py`.
- `LinkSongAudio` links one audio file to a saved song when an audio path is present. File: `src/video_mashup/commands/link_song_audio.py`.
- `DeleteSongTemplate` deletes one song template by name and publishes `SongTemplateDeleted` when the template existed. File: `src/video_mashup/commands/delete_song_template.py`.
- `RenameSongTemplate` renames one song template after checking that the new name is non-empty and unused. File: `src/video_mashup/commands/rename_song_template.py`.
- `LinkSongTemplateToAudio` moves one song template onto a scanned MP3's song row, sets that song's `audio_path` to the chosen file, and refreshes both template counts. File: `src/video_mashup/commands/link_song_template_to_audio.py`.
- `RefreshSongTemplateCount` recounts one song's templates and writes `songs.song_template_count`. File: `src/video_mashup/commands/refresh_song_template_count.py`.
- `PruneMissingMashups` deletes mash-up history rows whose project and XML files are both gone, and clears a missing XML path. File: `src/video_mashup/commands/prune_missing_mashups.py`.
- `RefineMatchCut` searches a native-frame window and returns the tightest visual cut. The landing time stays at or after the destination video's forward cursor. File: `src/video_mashup/commands/refine_match_cut.py`.
- `EmbedFrames` turns OpenCV frames into DINOv2 embedding bytes. File: `src/video_mashup/commands/embed_frames.py`.
- `EmbedVideos` embeds missing frames for scanned videos and saves them. A pending video that matches an identical stored video with embeddings copies those embeddings first. File: `src/video_mashup/commands/embed_videos.py`.
- `EmbedOneVideo` decodes one video's remaining frames and saves their embeddings. File: `src/video_mashup/commands/embed_one_video.py`.
- `CopyStoredEmbeddings` copies saved embeddings from one source video onto matching frame times. File: `src/video_mashup/commands/copy_stored_embeddings.py`.

## Query

A query answers a question and leaves the files alone.

- `FindVideoFiles` returns the relative paths of videos under a folder. File: `src/video_mashup/queries/find_video_files.py`.
- `FindAudioFiles` returns the relative paths of audio files under a folder, skipping hidden names. File: `src/video_mashup/queries/find_audio_files.py`.
- `FindAudioForSong` picks one indexed audio file whose cleaned title tokens match a song name. File: `src/video_mashup/queries/find_audio_for_song.py`.
- `FindAudioMatchesForTemplate` suggests scanned MP3s for a template name, or searches those MP3s by text. File: `src/video_mashup/queries/find_audio_matches_for_template.py`.
- `FindScannedAudioFolders` lists top-level scanned audio folders and their entry counts, including folders inferred from older audio file rows. File: `src/video_mashup/queries/find_scanned_audio_folders.py`.
- `FindProjectFiles` returns the `.json` project files directly inside a folder, sorted by filename. File: `src/video_mashup/queries/find_project_files.py`.
- `FindPreviewClips` returns every clip index, or 12 evenly spaced indexes when a mash-up has more than 12 clips. File: `src/video_mashup/queries/find_preview_clips.py`.
- `DefaultDbPath` returns `~/.video-mashup/fingerprints.sqlite3`. File: `src/video_mashup/queries/default_db_path.py`.
- `DefaultReportPath` returns `~/.video-mashup/candidates.html`. File: `src/video_mashup/queries/default_report_path.py`.
- `HammingDistance` returns the bit count between two 64-bit hex fingerprints. File: `src/video_mashup/queries/hamming_distance.py`.
- `HammingMatrix` returns the Hamming distances between two arrays of 64-bit fingerprints. File: `src/video_mashup/queries/hamming_matrix.py`.
- `ParseFingerprintHashes` turns stored hex fingerprints into a `uint64` array. File: `src/video_mashup/queries/parse_fingerprint_hashes.py`.
- `FindMatchCuts` compares frames from different videos and builds candidate pairs. File: `src/video_mashup/queries/find_match_cuts.py`.
- `DeduplicateMatchCuts` keeps one match when nearby frames fall within 2.0 seconds. File: `src/video_mashup/queries/deduplicate_match_cuts.py`.
- `RankCandidatePairs` sorts pairs and keeps the top `--top-pairs`. File: `src/video_mashup/queries/rank_candidate_pairs.py`.
- `RankVisualPairs` sorts scored cuts and pairs by visual similarity and keeps the top `--top-pairs`. File: `src/video_mashup/queries/rank_visual_pairs.py`.
- `FormatTimestamp` writes a sample time as `M:SS.ss`. File: `src/video_mashup/queries/format_timestamp.py`.
- `FindPlanVideos` returns the scanned videos named on the command line, or every video with frames. File: `src/video_mashup/queries/find_plan_videos.py`.
- `FindOpeningShot` picks the first video and in time from the strongest cross-video match, and can list up to 15 strong openings. File: `src/video_mashup/queries/find_opening_shot.py`.
- `FindNextCut` picks the next match cut inside the shot window, using only frames at or after each destination video's forward cursor. File: `src/video_mashup/queries/find_next_cut.py`.
- `BuildMashupShots` tries strong openings, walks match cuts until the target length or no further cut, respects `--max-videos`, and advances a forward-only cursor for each source video. File: `src/video_mashup/queries/build_mashup_shots.py`.
- `GroupStoredFrames` groups stored frames by video id. File: `src/video_mashup/queries/group_stored_frames.py`.
- `ReadProjectFile` reads `mashup.json` and returns validated shots. File: `src/video_mashup/queries/read_project_file.py`.
- `IsStillImage` reports whether a path is a `.jpg`, `.jpeg`, `.png`, or `.webp` still. File: `src/video_mashup/queries/is_still_image.py`.
- `ReadImageSize` reads width and height from a still image. File: `src/video_mashup/queries/read_image_size.py`.
- `FindPhotos` returns the sorted still-image paths under one or more folders, including subfolders. File: `src/video_mashup/queries/find_photos.py`.
- `ParsePhotoUnder` reads a photo cutoff from text and returns nothing when the value is missing, not a number, or not greater than 0. File: `src/video_mashup/queries/parse_photo_under.py`.
- `FindLongSongDurations` returns the song cut lengths that stay at or above the photo cutoff. File: `src/video_mashup/queries/find_long_song_durations.py`.
- `PickPhotos` picks photo paths at random with no repeats until every photo has been used once. It raises `NoPhotosFound` when the folder list has no still images. File: `src/video_mashup/queries/pick_photos.py`.
- `InsertPhotoShots` places photo shots at the short song-cut positions and keeps video shots on the long cuts. File: `src/video_mashup/queries/insert_photo_shots.py`.
- `IsShortCut` reports whether a song cut is shorter than the photo cutoff. File: `src/video_mashup/queries/is_short_cut.py`.
- `BuildPhotoFilledShots` inserts photo shots for short song cuts and returns the song shots followed by re-indexed recap shots. File: `src/video_mashup/queries/build_photo_filled_shots.py`.
- `FindVideoDate` returns the calendar date of a video from its path or stored modified time. File: `src/video_mashup/queries/find_video_date.py`.
- `KeepsDatesApart` returns whether different dates stay on for these videos. File: `src/video_mashup/queries/keeps_dates_apart.py`.
- `FindMissingVideos` returns stored videos in scope whose files are no longer on disk. File: `src/video_mashup/queries/find_missing_videos.py`.
- `FindGroups` counts videos in each group and includes ungrouped videos. File: `src/video_mashup/queries/find_groups.py`.
- `FindGroupTopicCounts` keeps the topic counts for the groups the window is showing. File: `src/video_mashup/queries/find_group_topic_counts.py`.
- `FindVideoFolders` lists the folders inside every topic, with each folder's videos. File: `src/video_mashup/queries/find_video_folders.py`.
- `FindMakeVideos` returns the video paths Make should use for a topic or one folder, and rejects an unknown topic or folder. File: `src/video_mashup/queries/find_make_videos.py`.
- `NeedsDateWarning` returns whether Make should warn that Different dates cannot do anything for the chosen shape. File: `src/video_mashup/queries/needs_date_warning.py`.
- `LoadUiChoices` reads the topics, folders and songs for the desktop window. File: `src/video_mashup/queries/load_ui_choices.py`.
- `GroupSongs` groups scanned songs by clean title, picks a default version, and marks a group when any version has `song_template_count` above zero. File: `src/video_mashup/queries/group_songs.py`.
- `ReadSongXml` reads a Final Cut Pro 7 song XML, skips video-linked audio clips, and returns the song segments, audio path, and ignored video clip count. File: `src/video_mashup/queries/read_song_xml.py`.
- `ExtractSongCuts` turns song template segments into interior cut timestamps and quiet ranges. File: `src/video_mashup/queries/extract_song_cuts.py`.
- `ReadSongXmlSequence` opens a song XML and returns its sequence, frame rate, and audio tracks. File: `src/video_mashup/queries/read_song_xml_sequence.py`.
- `DecodeSongXmlPath` turns a Filmora `pathurl` into a local file path. File: `src/video_mashup/queries/decode_song_xml_path.py`.
- `FindVideoLinkedAudio` counts video clips in a song XML and returns the audio clip ids linked to those video clips. File: `src/video_mashup/queries/find_video_linked_audio.py`.
- `ReadAudioMetadata` reads an audio file's title, artist, and duration with `ffprobe`, and falls back to the file stem when tags or `ffprobe` are missing. File: `src/video_mashup/queries/read_audio_metadata.py`.
- `ListSongXmlTracks` lists each audio track in a song XML with its clip count and audio path, skipping video-linked audio clips and omitting a track with no remaining clips. `from_sequence` lists those tracks from an already parsed sequence. File: `src/video_mashup/queries/list_song_xml_tracks.py`.
- `ListSongTemplates` returns every saved song template, or the templates for one song, sorted by name. File: `src/video_mashup/queries/list_song_templates.py`.
- `FindLinkableSongTemplates` returns song templates that still need an audio link, or every template when already-linked templates are included. File: `src/video_mashup/queries/find_linkable_song_templates.py`.
- `FindSongExportSegments` returns a song's template cuts for mash-up export, trimmed to the song portion of the timeline. File: `src/video_mashup/queries/find_song_export_segments.py`.
- `FindNextMashupPath` returns a timestamped project path from the topic, artist, and song name in a folder. File: `src/video_mashup/queries/find_next_mashup_path.py`.
- `FindGroupVideos` returns the stored paths of videos in one group, sorted. File: `src/video_mashup/queries/find_group_videos.py`.
- `FindVideoOrientation` returns landscape, portrait, square, or unknown from width and height. File: `src/video_mashup/queries/find_video_orientation.py`.
- `FindOrientationVideos` groups stored videos by orientation and can keep one orientation. File: `src/video_mashup/queries/find_orientation_videos.py`.
- `FindForgetVideos` returns stored videos that match a path, a group, or both. File: `src/video_mashup/queries/find_forget_videos.py`.
- `ScoreFrameSimilarity` returns a `0.0`–`1.0` spatial color, orientation, and layout score for two frames or two `FrameFeatures`. File: `src/video_mashup/queries/score_frame_similarity.py`.
- `ExtractFrameFeatures` resizes one frame to 160×90 and returns its spatial HSV grid, edge-orientation grid, and luminance layout. File: `src/video_mashup/queries/extract_frame_features.py`.
- `CosineMatrix` returns cosine similarities between two sets of stored embedding blobs. File: `src/video_mashup/queries/cosine_matrix.py`.
- `FindEmbeddingCuts` builds candidate pairs from stored embeddings, skips pairs below the minimum cosine score, and keeps the strongest distinct cuts up to `max_cuts`. Cached refined cuts replace coarse timestamps and blend the refined score. The cache lookup uses `FindCachedRefinedCut`. File: `src/video_mashup/queries/find_embedding_cuts.py`.
- `FindSavedMatchCuts` returns saved embedding cuts for the chosen videos when every stamp and saved setting is still current. Cached refined cuts are read through `FindCachedRefinedCut`. File: `src/video_mashup/queries/find_saved_match_cuts.py`.
- `FindPlanPairs` returns saved embedding cuts for batch planning after `plan` has filled the table. File: `src/video_mashup/queries/find_plan_pairs.py`.
- `FindEmbeddingOpenings` ranks embedding openings by cut score, remaining footage, path, and start time. File: `src/video_mashup/queries/find_embedding_openings.py`.
- `EvaluateSeamCut` scores the top embedding cuts with a refined visual seam, rejects a seam below `--min-visual-score`, and returns the refined timestamps. File: `src/video_mashup/queries/evaluate_seam_cut.py`.
- `WalkEmbeddingShots` walks embedding match cuts until the target length or no further cut, and records the weakest and average seam scores. File: `src/video_mashup/queries/walk_embedding_shots.py`.
- `BuildEmbeddingShots` tries strong embedding openings and ranks mash-ups by capped length, weakest seam, average seam, and video count. Each landing stays at or after that video's forward cursor. File: `src/video_mashup/queries/build_embedding_shots.py`.
- `RefineShotSequence` refines each chosen embedding transition with nearby native frames and keeps the original cut when refinement cannot run. A cache hit reuses the stored refined timestamps. Outside song plans, a refined in time stays at or after the previous out time of that same video. File: `src/video_mashup/queries/refine_shot_sequence.py`.
- `FindFilenameTokens` returns the descriptive tokens in a filename stem and reports whether two videos share one. File: `src/video_mashup/queries/find_filename_tokens.py`.
- `BuildPairPlanPath` returns the JSON path for one pair, adding a numeric suffix when that name is already used. File: `src/video_mashup/queries/build_pair_plan_path.py`.
- `FindSongByQuery` resolves a `--song` name, path, word query, or `random` to one saved song. File: `src/video_mashup/queries/find_song_by_query.py`.
- `BuildSongSegments` turns cut timestamps, a duration, and speaking ranges into ordered song segments. File: `src/video_mashup/queries/build_song_segments.py`.
- `FindSongDurations` reads shot lengths from a song template, or from the song duration when no template cuts exist. File: `src/video_mashup/queries/find_song_durations.py`.
- `BuildEmbeddingIndex` decodes stored embedding blobs once into per-video float64 times and normalized matrices. File: `src/video_mashup/queries/build_embedding_index.py`.
- `FindSeamlessScoreGroup` returns the high, medium, or low seamless score group for one score. File: `src/video_mashup/queries/find_seamless_score_group.py`.
- `FindSongEmbeddingCut` scores pre-decoded embeddings at or after each video's earliest allowed start. Any matching frames between two videos must have unique frame number pairs. It prefers a high seamless score, then a medium seamless score, then a low seamless score, then the match that skips the least footage after the video's earliest allowed start, then the frame pair that would play, used least, then the two videos with the fewest cuts so far, then the landing that overlaps the fewest earlier shots, then the best match. File: `src/video_mashup/queries/find_song_embedding_cut.py`.
- `FindSongAllowedVideos` returns the videos a song cut may use, applying `--max-videos`, `--different-dates`, and `--same-name`. File: `src/video_mashup/queries/find_song_allowed_videos.py`.
- `FindSongHashCut` finds the hash match for one song cut at or after each video's earliest allowed start. Any matching frames between two videos must have unique frame number pairs. It prefers the frame pair that would play, used least, then the two videos with the fewest cuts so far, then the landing that overlaps the fewest earlier shots, then the best match. File: `src/video_mashup/queries/find_song_hash_cut.py`.
- `FindNearestFrameTime` returns the scanned time nearest a moment, and the earlier time on a tie. File: `src/video_mashup/queries/find_nearest_frame_time.py`.
- `FindSongShotUses` reads the shots planned so far and returns the source frame, frame partners, pair uses, video-pair cuts, and each video's earliest allowed start. A shot that starts before that video's earliest start means the videos started over, so every earliest start is cleared. When the search settings say to clear starts, this cut gets no earliest starts. Frame times are loaded for every video in the search settings. File: `src/video_mashup/queries/find_song_shot_uses.py`.
- `FindCachedRefinedCut` looks up a saved refined cut in either video order and returns it in the order asked for. File: `src/video_mashup/queries/find_cached_refined_cut.py`.
- `FindSongPlayedTime` returns the landing time that would play, using a saved refined cut only when enough footage remains, the refined time is at or after the video's earliest allowed start, and the unique frame number pair rule allows it. It also returns the scanned frame nearest a played time. File: `src/video_mashup/queries/find_song_played_time.py`.
- `KeepSongSavedCut` uses a saved refined landing only when that landing keeps unique frame number pairs against the cuts already in the song. File: `src/video_mashup/queries/keep_song_saved_cut.py`.
- `KeepUniqueFramePairs` starts from the snapped picked song shots and keeps each later refined start only when every frame number pair in the song stays unique and clips of that video that were in order stay in order. File: `src/video_mashup/queries/keep_unique_frame_pairs.py`.
- `SongClipsStayInOrder` answers whether a refined start keeps neighboring clips of the same video in order. Neighbors are that video's own clips. A pair that was already out of order after a start-over does not limit the move. The check uses the clips as they stand, including refined starts already kept. File: `src/video_mashup/queries/song_clips_stay_in_order.py`.
- `FindMatchedPairs` returns the matched frame pairs in a shot list, one entry per matched cut. Each side is the scanned frame nearest the shot's final time, and either order is stored as the same pair. Variety cuts and recap shots are left out. File: `src/video_mashup/queries/find_matched_pairs.py`.
- `FindIdenticalStoredVideo` returns a stored video whose file is still unchanged on disk and whose bytes match a new path, when the sample rate also matches. File: `src/video_mashup/queries/find_identical_stored_video.py`.
- `FindSameSizeVideos` returns stored videos with one file size and a different path, ordered by id. File: `src/video_mashup/queries/find_same_size_videos.py`.
- `FindNearestScannedFrame` reads each requested video's frame times once for one saved mash-up and returns the nearest scanned time for each moment through `FindNearestFrameTime`. File: `src/video_mashup/queries/find_nearest_scanned_frame.py`.
- `FindSongLiveChoice` picks the next song-plan cut by live frame comparison. The cut finders skip a landing before the video's earliest allowed start. File: `src/video_mashup/queries/find_song_live_choice.py`.
- `FindSongHighChoice` looks for a high seamless score from the videos already allowed, then from any allowed video when `--max-videos` is already full. It uses embeddings only, and it returns no choice when the current video has no embeddings. File: `src/video_mashup/queries/find_song_high_choice.py`.
- `FindSongFreshChoice` searches again with the full video list when `--max-videos` is already full and the current set has no remaining choice. File: `src/video_mashup/queries/find_song_fresh_choice.py`.
- `WalkSongOpenings` tries song openings and builds the shot list. At each cut it takes a high seamless score from the current videos, then a high seamless score from a new video, then the live choice, or the fresh choice when the current set is dry. When the lowest allowed score is under the plan's limit, a cut with no usual choice may take a low seamless score. Both of those searches keep each video moving forward. Only when starting over is allowed and no forward cut exists does the same search run again with earliest starts cleared, first at the usual limit and then at a low score. It stops after at most 25 failed openings, and it skips a used video combination when another finished plan exists. File: `src/video_mashup/queries/walk_song_openings.py`.
- `BuildSongShots` builds one match-cut shot for each song duration. It asks `WalkSongOpenings` once at the plan's seamless score limit, keeping each video forward. If no opening finishes, it walks again with a lower allowed score, still forward. If that also fails, it walks once more with low scores and starting over allowed. A saved refined landing is used only when it keeps unique frame number pairs. After refining and snapping, each later start is kept only when the whole song still keeps those pairs unique and clips of that video that were in order stay in order. Footage may repeat after a start-over. File: `src/video_mashup/queries/build_song_shots.py`.
- `BuildSongRecapPieces` splits each song shot into pieces of about one second, or one piece when the shot is shorter. File: `src/video_mashup/queries/build_song_recap_pieces.py`.
- `PickSongRecapPieces` picks evenly spaced recap pieces, raises the count until they cover the recap length, and prefers a different video from the previous piece. File: `src/video_mashup/queries/pick_song_recap_pieces.py`.
- `TrimSongRecapPieces` caps long pieces at one second and takes any small excess evenly off the picked pieces. File: `src/video_mashup/queries/trim_song_recap_pieces.py`.
- `BuildSongRecapShots` picks recap clips of about one second from footage already shown in the song part, spread across that song part and kept in the order they were shown. File: `src/video_mashup/queries/build_song_recap_shots.py`.
- `BuildVarietyShots` cycles videos forward from `0.0`, switches videos on every shot, and skips frame matching. When no full plan exists and at least one clip fits, it raises `NotEnoughContentError` with the longest shorter plan. File: `src/video_mashup/queries/build_variety_shots.py`.
- `WalkVarietyShots` walks one variety start and can stop after the last whole cut that fits. File: `src/video_mashup/queries/walk_variety_shots.py`.
- `SnapSongShots` fits each song shot to its duration, keeps the in time inside the video, and sets each cut's from time to that shot's out time and its to time to the next shot's in time. File: `src/video_mashup/queries/snap_song_shots.py`.

## Value object

A value object is a small frozen record passed from one command to another. It has no `call`.

- `FrameFingerprint` holds one sample time and its fingerprint. File: `src/video_mashup/value_objects/frame_fingerprint.py`.
- `VideoFrames` holds one video's path, frame rate, duration, and sampled fingerprints. File: `src/video_mashup/value_objects/video_frames.py`.
- `CachedVideo` holds one stored video row, including its optional topic group, width, and height. File: `src/video_mashup/value_objects/cached_video.py`.
- `ScanResult` holds how many videos were scanned or cached, the frame count, and the database path. File: `src/video_mashup/value_objects/scan_result.py`.
- `StoredFrame` holds one stored video id, sample time, and fingerprint. File: `src/video_mashup/value_objects/stored_frame.py`.
- `MatchCut` holds one matching frame pair, its Hamming distance, and an optional visual similarity score. File: `src/video_mashup/value_objects/match_cut.py`.
- `FramePair` holds two scanned frames, one from each of two videos, with each time kept on its own path. File: `src/video_mashup/value_objects/frame_pair.py`.
- `SongShotUses` holds the source frame and answers the partner of a frame in another video, whether a frame is taken, whether two frames may be a pair, how often a frame pair was used, how many cuts already join two videos, and the earliest start a video may use. A video with no earliest start answers `0.0`. File: `src/video_mashup/value_objects/song_shot_uses.py`.
- `SeamlessScoreGroup` names the high, medium, and low seamless score groups, ordered so a high seamless score sorts first. The same file holds the high limit `0.85` and the low limit `0.65`. File: `src/video_mashup/value_objects/seamless_score_group.py`.
- `CandidatePair` holds two video paths, the distinct cuts, and the distance stats. File: `src/video_mashup/value_objects/candidate_pair.py`.
- `CandidatesResult` holds the video count, max distance, ranked pairs, and report path. File: `src/video_mashup/value_objects/candidates_result.py`.
- `ShotTransition` holds one cut type, distance, and the two timestamps. File: `src/video_mashup/value_objects/shot_transition.py`.
- `MashupShot` holds one planned shot, its optional outgoing cut, and whether the shot is part of a recap. File: `src/video_mashup/value_objects/mashup_shot.py`.
- `RecapPiece` holds one recap piece's video, times, and the song shot it came from. File: `src/video_mashup/value_objects/recap_piece.py`.
- `MashupPlan` holds the plan settings, shots, total duration, output path, and optional song name. File: `src/video_mashup/value_objects/mashup_plan.py`.
- `PlannedCut` holds the next video and the cut timestamps chosen for one shot. File: `src/video_mashup/value_objects/planned_cut.py`.
- `ProjectShot` holds one exported shot's path and in/out times. File: `src/video_mashup/value_objects/project_shot.py`.
- `VideoMetadata` holds one source video's size, frame rate, and duration. File: `src/video_mashup/value_objects/video_metadata.py`.
- `ExportResult` holds the shot count, duration, fps, and saved XML path. File: `src/video_mashup/value_objects/export_result.py`.
- `PruneResult` holds how many videos and frames were removed, how many videos remain, and the database path. File: `src/video_mashup/value_objects/prune_result.py`.
- `EmbedResult` holds how many videos and frames were embedded, skipped, already stored, or copied from an identical video. File: `src/video_mashup/value_objects/embed_result.py`.
- `FrameFeatures` holds one resized frame's spatial HSV grid, edge-orientation grid, and luminance layout. File: `src/video_mashup/value_objects/frame_features.py`.
- `SavedMashup` holds one recorded mash-up combination, project path, and optional XML path. File: `src/video_mashup/value_objects/saved_mashup.py`.
- `RefinedCut` holds one coarse sample cut and the refined timestamps and frame score stored for it. File: `src/video_mashup/value_objects/refined_cut.py`.
- `SongCuts` holds one scanned song's name, artist, paths, duration, kept cut timestamps, speaking ranges, and ignored video clip count from an XML import. File: `src/video_mashup/value_objects/song_cuts.py`.
- `SongGroup` holds one clean song title, the default version, every scanned version in that group, and whether any version has a song template. File: `src/video_mashup/value_objects/song_group.py`.
- `SongSegment` holds one song slice start, end, and whether that slice is a speaking part. File: `src/video_mashup/value_objects/song_segment.py`.
- `SavedSongTemplate` holds one saved song template id, song id, name, source path, duration, created time, and ordered cuts. File: `src/video_mashup/value_objects/saved_song_template.py`.
- `SongTemplate` holds one song XML name, optional audio path, duration, segments, and ignored video clip count. File: `src/video_mashup/value_objects/song_template.py`.
- `IgnoredXmlVideo` holds the video clip count and linked audio clip ids found in one song XML. File: `src/video_mashup/value_objects/ignored_xml_video.py`.
- `SongXmlTrack` holds one song XML audio track number, clip count, and optional audio path. File: `src/video_mashup/value_objects/song_xml_track.py`.
- `PlanDefaults` holds the default plan lengths, match limits, and export frame rate. Seamless mash-ups use a 4–8 second shot range. File: `src/video_mashup/value_objects/plan_defaults.py`.
- `VideoFolder` holds one topic folder's name and the video paths inside it. File: `src/video_mashup/value_objects/video_folder.py`.
- `UiChoices` holds the topics, folders, songs and song groups shown in the desktop window. File: `src/video_mashup/value_objects/ui_choices.py`.
- `SongCutChoice` holds the video, start time, and distance chosen for one song cut. File: `src/video_mashup/value_objects/song_cut_choice.py`.
- `SongSearchSettings` holds the videos, frames, durations, and search limits used while planning a song. One flag clears earliest starts for a single cut that is allowed to start over. File: `src/video_mashup/value_objects/song_search_settings.py`.
- `PreviewClip` holds one preview thumbnail, clip index, source filename, and duration. File: `src/video_mashup/value_objects/preview_clip.py`.
- `PreviewMashup` holds one mash-up card: names, optional song, clip count, duration, source videos, and shown clips. File: `src/video_mashup/value_objects/preview_mashup.py`.
- `AudioFile` holds one indexed audio path, stem name, created time, and optional linked song id. File: `src/video_mashup/value_objects/audio_file.py`.
- `AudioMetadata` holds one audio file's title, artist, and duration. File: `src/video_mashup/value_objects/audio_metadata.py`.
- `ScanAudioResult` holds how many audio files were saved, how many songs were created, how many songs matched, how many unchanged files were skipped, and the database path. File: `src/video_mashup/value_objects/scan_audio_result.py`.
- `ScannedAudioFolder` holds one scanned audio folder path and how many entries it has. File: `src/video_mashup/value_objects/scanned_audio_folder.py`.

## Repository

A repository reads and writes stored data. Other code asks the repository instead of opening the database or the settings file itself.

- `FingerprintStore` opens one connection, creates or upgrades the `videos` and `frames` tables, creates the `frames_by_video` index, looks up a stored video, lists videos and frames, updates a video group, and stores width and height. File: `src/video_mashup/repositories/fingerprint_store.py`.
- `cached_video_row` holds the videos column list and turns one videos row into a `CachedVideo`. File: `src/video_mashup/repositories/cached_video_row.py`.
- `FrameEmbeddings` lists frames that still need embeddings, lists same-size stored videos that already have embeddings, loads one video's stored embeddings, and saves embeddings in a transaction. File: `src/video_mashup/repositories/frame_embeddings.py`.
- `SaveVideoFrames` upserts one video and replaces that video's frames in a transaction. File: `src/video_mashup/repositories/save_video_frames.py`.
- `DeleteVideos` deletes video ids in a transaction and returns how many frames were removed. File: `src/video_mashup/repositories/delete_videos.py`.
- `MashupHistory` creates the `mashups` table, records planned combinations and their pair counts in one transaction, updates exported XML paths, and finds mash-ups that already used a video pair. File: `src/video_mashup/repositories/mashup_history.py`.
- `PairUseCounts` creates the `pair_uses` table, adds matched frame pairs on a given connection, and reads every saved count. File: `src/video_mashup/repositories/pair_use_counts.py`.
- `RefinedCutCache` creates the `refined_cuts` table, saves one refined cut, finds it by rounded coarse times, loads every cached cut, and deletes cuts that mention given video paths. File: `src/video_mashup/repositories/refined_cut_cache.py`.
- `MatchCutStore` creates the saved match-cut tables, replaces saved cuts and video stamps for the requested videos, and reads those rows back. File: `src/video_mashup/repositories/match_cut_store.py`.
- `RenameGroupRows` updates every SQLite column that stores a group name. File: `src/video_mashup/repositories/rename_group_rows.py`.
- `SongLibrary` creates the `songs` table, upserts one song by name, ensures a song exists without replacing its source path, finds a song or its id, lists every saved song, stores the artist, writes `song_template_count`, and writes `audio_path`. File: `src/video_mashup/repositories/song_library.py`.
- `EnsureSongColumns` adds missing `songs` columns, backfills `song_template_count` from existing templates, and hands a table that still has `cuts_json` or `speaking_json` to `MigrateSongJsonColumns`. File: `src/video_mashup/repositories/ensure_song_columns.py`.
- `MigrateSongJsonColumns` copies legacy song cuts and speaking ranges into `song_templates` and `song_cuts` when a song has no template yet, then drops `cuts_json` and `speaking_json`. File: `src/video_mashup/repositories/migrate_song_json_columns.py`.
- `EnsureAudioFileColumns` adds missing `audio_files` columns for song links, file size, and modified time. File: `src/video_mashup/repositories/ensure_audio_file_columns.py`.
- `SongTemplateStore` creates the `song_templates` and `song_cuts` tables, upserts one template by name, replaces that template's cuts, finds a template, lists templates for one song, counts templates for one song, deletes one template by name, and deletes every template for one song. Each cut stores start, end, and a quiet flag. File: `src/video_mashup/repositories/song_template_store.py`.
- `ConnectSongTemplateStore` opens the song template SQLite connection and creates the song, template, and cut tables. File: `src/video_mashup/repositories/connect_song_template_store.py`.
- `AudioLibrary` creates the `audio_files` table, upserts one audio file by path, links a filepath to a song, lists files for one song, lists every indexed file, counts songs with a linked audio file, and deletes hidden rows. File: `src/video_mashup/repositories/audio_library.py`.
- `ScannedAudioFolderStore` creates the `scanned_audio_folders` table, upserts one scanned folder by path, and lists every recorded folder. File: `src/video_mashup/repositories/scanned_audio_folder_store.py`.
- `UiPreferences` reads and writes the desktop photo folders, photo cutoff, and output folders in `QSettings`. File: `src/video_mashup/repositories/ui_preferences.py`.
- `NoUiPreferences` is the do-nothing stand-in when the window has no saved settings. File: `src/video_mashup/repositories/no_ui_preferences.py`.

## Entry point

An entry point is the command-line program. It reads the arguments and calls the command that does the work.

- `cli.py` dispatches `scan`, `scan-audio`, `scan-song`, `candidates`, `plan`, `preview`, `export`, `export-review`, `replace-template`, `delete-template`, `templates`, `prune`, `embed`, `groups`, `rename-group`, `matches`, `forget`, and `ui`. File: `src/video_mashup/entry_points/cli.py`.
- `cli_parser.py` builds the argument parser for every command. File: `src/video_mashup/entry_points/cli_parser.py`.
- `scan_subcommand.py` checks the folder and `--fps`, then calls `ScanVideos`. File: `src/video_mashup/entry_points/scan_subcommand.py`.
- `scan_audio_subcommand.py` checks the folder, then calls `ScanAudio`, prints live progress, and prints the saved, created, and matched counts. File: `src/video_mashup/entry_points/scan_audio_subcommand.py`.
- `scan_song_subcommand.py` checks `PATH`, `--threshold`, `--min-gap`, and `--force`, then calls `ScanSong` and prints progress. File: `src/video_mashup/entry_points/scan_song_subcommand.py`.
- `candidates_subcommand.py` checks the database and flags, then calls `RankCandidates`. File: `src/video_mashup/entry_points/candidates_subcommand.py`.
- `candidates_summary.py` prints the ranked plain-text summary. File: `src/video_mashup/entry_points/candidates_summary.py`.
- `plan_subcommand.py` checks the database and flags, then calls `PlanMashup`. File: `src/video_mashup/entry_points/plan_subcommand.py`.
- `RefuseRecapOptions` refuses `--recap-length` without `--song`, with a value that is not greater than 0, or together with `--pairs-dir`. File: `src/video_mashup/entry_points/refuse_recap_options.py`.
- `plan_summary.py` prints the saved mash-up summary and the pair-plan batch summary. File: `src/video_mashup/entry_points/plan_summary.py`.
- `preview_subcommand.py` checks the path, writes the gallery, and opens it unless `--no-open` is set. File: `src/video_mashup/entry_points/preview_subcommand.py`.
- `export_subcommand.py` checks `--fps`, then calls `ExportTimeline`. File: `src/video_mashup/entry_points/export_subcommand.py`.
- `ExportReviewSubcommand` checks `--fps`, then calls `ExportSongReviewXml` and prints the song name, cut count, and output path. File: `src/video_mashup/entry_points/export_review_subcommand.py`.
- `ReplaceTemplateSubcommand` parses `--song-tracks`, calls `ReplaceSongMasterTemplate`, and prints the song name and cut count. File: `src/video_mashup/entry_points/replace_template_subcommand.py`.
- `DeleteTemplateSubcommand` calls `DeleteSongTemplate` and prints a confirmation, or `Template not found` when the name is missing. File: `src/video_mashup/entry_points/delete_template_subcommand.py`.
- `TemplatesSubcommand` calls `ListSongTemplates` and prints each template name, or `No song templates found.` when none are saved. File: `src/video_mashup/entry_points/templates_subcommand.py`.
- `prune_subcommand.py` checks the database and optional folder, then calls `PruneMissingVideos` and `PruneMissingMashups`. File: `src/video_mashup/entry_points/prune_subcommand.py`.
- `embed_subcommand.py` checks `--batch-size` and the database, then calls `EmbedVideos`. File: `src/video_mashup/entry_points/embed_subcommand.py`.
- `groups_subcommand.py` lists groups or the videos in one group. File: `src/video_mashup/entry_points/groups_subcommand.py`.
- `rename_group_subcommand.py` checks the database, then calls `RenameGroup`. File: `src/video_mashup/entry_points/rename_group_subcommand.py`.
- `forget_subcommand.py` checks that a path or group was given, then calls `ForgetVideos`. File: `src/video_mashup/entry_points/forget_subcommand.py`.
- `matches_subcommand.py` checks the database and flags, then calls `SaveMatchCuts` and prints each compared pair. File: `src/video_mashup/entry_points/matches_subcommand.py`.
- `ui_subcommand.py` checks the database, then calls `OpenDesktopUi`. File: `src/video_mashup/entry_points/ui_subcommand.py`.

## Factory

A factory chooses one strategy and returns it ready to call.

- `ShotStrategyFactory` returns `VarietyStrategy` when the strategy is `variety`. For `smooth`, it returns `SongMatchStrategy` when song durations are present, `EmbeddingMatchStrategy` when at least two chosen videos have embeddings, and `HashMatchStrategy` otherwise. Any other strategy name raises `ValueError`. File: `src/video_mashup/factories/shot_strategy_factory.py`.

## Strategy

A strategy builds one mash-up shot sequence. Each strategy stores only the inputs it needs and exposes `call() -> tuple[MashupShot, ...]`.

- `SongMatchStrategy` builds song-timed shots with `BuildSongShots`. File: `src/video_mashup/strategies/song_match_strategy.py`.
- `EmbeddingMatchStrategy` builds embedding match shots with `BuildEmbeddingShots`. File: `src/video_mashup/strategies/embedding_match_strategy.py`.
- `HashMatchStrategy` builds dHash match shots with `BuildMashupShots`. File: `src/video_mashup/strategies/hash_match_strategy.py`.
- `VarietyStrategy` builds forward-only shots that switch videos on every cut, with song durations or a target length. File: `src/video_mashup/strategies/variety_strategy.py`.

## Presenter

A presenter turns a result into text or HTML. It does not read the database.

- `RenderCandidatesReport` builds the self-contained HTML page. File: `src/video_mashup/presenters/render_candidates_report.py`.
- `RenderCutCard` builds one side-by-side cut, including a missing-video placeholder. File: `src/video_mashup/presenters/render_cut_card.py`.
- `RenderFcpXml` builds the Final Cut Pro 7 `xmeml` document. File: `src/video_mashup/presenters/render_fcp_xml.py`.
- `AppendFcpClip` adds one video or audio clipitem, including file metadata and optional links. File: `src/video_mashup/presenters/append_fcp_clip.py`.
- `AppendFcpImageClip` adds one still-image clipitem with Filmora's virtual duration and no audio media. File: `src/video_mashup/presenters/append_fcp_image_clip.py`.
- `AppendSlicedAudioTrack` adds one audio track of song-cut clipitems that share one audio file. File: `src/video_mashup/presenters/append_sliced_audio_track.py`.
- `AppendSongAudioTracks` splits quiet and song segments onto separate audio tracks and writes them with `AppendSlicedAudioTrack`. File: `src/video_mashup/presenters/append_song_audio_tracks.py`.
- `RenderSongReviewXml` builds a Filmora review XML with the full source video and sliced song audio. File: `src/video_mashup/presenters/render_song_review_xml.py`.
- `AppendFcpAudioClip` adds one song audio clip. The clip spans the sequence, or ends where the song ends when the project has a recap. File: `src/video_mashup/presenters/append_fcp_audio_clip.py`.
- `AppendFcpXml` writes one XML text node, frame rate, or zeroed NDF timecode. File: `src/video_mashup/presenters/append_fcp_xml.py`.
- `RenderPreviewHtml` builds the self-contained mash-up preview page. File: `src/video_mashup/presenters/render_preview_html.py`.
- `FormatAmount` writes a count with its singular or plural word. File: `src/video_mashup/presenters/format_amount.py`.
- `FormatLength` writes a length in seconds as minutes and seconds. File: `src/video_mashup/presenters/format_length.py`.
- `FormatMusicVideoMade` writes the Music Video status line with the song name, clip count, length, and output path. File: `src/video_mashup/presenters/format_music_video_made.py`.
- `CleanSongTitle` turns a scanned song name into a clean display title. File: `src/video_mashup/presenters/clean_song_title.py`.

## Event

An event is a frozen record of something that already happened. The bus delivers it to subscribed handlers.

- `DomainEventBus` keeps handlers by event name and calls each subscribed handler when that event is published. File: `src/video_mashup/events/domain_event_bus.py`.
- `SongTemplateCreated` records that one song template was saved. File: `src/video_mashup/events/song_template_created.py`.
- `SongTemplateDeleted` records that one song template was deleted. File: `src/video_mashup/events/song_template_deleted.py`.
- `BuildEventBus` builds a bus and subscribes `RefreshSongTemplateCountHandler` to both song template events. File: `src/video_mashup/factories/build_event_bus.py`.

## Event Handler

An event handler reacts to one published event. It calls a command and does no other work.

- `RefreshSongTemplateCountHandler` asks `RefreshSongTemplateCount` to refresh the song named by the event. File: `src/video_mashup/event_handlers/refresh_song_template_count_handler.py`.

## View

A view is a desktop window or dialog. It shows choices and asks before a mash-up is made.

- `MashupWindow` holds the Music Video, Seamless Video, and Tools tabs, plus a bottom status bar. File: `src/video_mashup/views/mashup_window.py`.
- `StatusBar` shows the current task label and a compact progress bar. File: `src/video_mashup/views/status_bar.py`.
- `BackgroundTaskRunner` runs one callable on a worker thread and reports progress on the main thread. File: `src/video_mashup/views/background_task_runner.py`.
- `BackgroundTaskWorker` calls the work function and emits success, failure, or progress. File: `src/video_mashup/views/background_task_worker.py`.
- `TabMakeRunner` starts a make task, updates the status bar, retries a shorter plan after confirmation, and can show a warning when photo folders have no photos. File: `src/video_mashup/views/tab_make_runner.py`.
- `TitledSection` draws a bordered box with a title and holds the controls for one part of a tab. File: `src/video_mashup/views/titled_section.py`.
- `SectionSplitter` stacks those boxes vertically, keeps a visible drag handle between them, and does not let a box collapse away. File: `src/video_mashup/views/section_splitter.py`.
- `MusicVideoTab` shows Sources, Song, Orientation, Photos, and Output sections. Different dates sits in Sources. File: `src/video_mashup/views/music_video_tab.py`.
- `MusicVideoSections` builds those Music Video sections and stacks them in a vertical splitter. File: `src/video_mashup/views/music_video_sections.py`.
- `PhotoFillControls` holds the optional photo folder list and the cutoff for short song cuts. File: `src/video_mashup/views/photo_fill_controls.py`.
- `PhotoFolderList` adds photo folders and removes the selected folder. File: `src/video_mashup/views/photo_folder_list.py`.
- `PhotoUnderPicker` shows the editable cutoff for filling short song cuts with photos. File: `src/video_mashup/views/photo_under_picker.py`.
- `WarningDialog` shows a warning message with an OK button. File: `src/video_mashup/views/warning_dialog.py`.
- `SeamlessVideoTab` shows Sources, Length, Orientation, and Output sections. Different dates sits in Sources. File: `src/video_mashup/views/seamless_video_tab.py`.
- `OutputFolderPicker` shows the current output folder and lets the user choose another folder. File: `src/video_mashup/views/output_folder_picker.py`.
- `ShapeChoice` shows the Landscape and Portrait choices in an exclusive button group and returns the selected orientation. The Orientation section title names the choice. File: `src/video_mashup/views/shape_choice.py`.
- `LengthPicker` sets a seamless target length with preset buttons and an editable seconds box. The Length section title names the choice. File: `src/video_mashup/views/length_picker.py`.
- `ToolsTab` shows Scan Videos, Scan Audio, Import Template, and Link Templates sub-tabs. File: `src/video_mashup/views/tools_tab.py`.
- `ScanVideosSection` chooses a video folder and optional group, scans videos in the background, and reports progress. File: `src/video_mashup/views/scan_videos_section.py`.
- `ScanGroupPicker` lists the existing groups in an editable box, accepts a new typed name, and treats an empty box as no group. File: `src/video_mashup/views/scan_group_picker.py`.
- `ScanAudioSection` chooses an audio folder, scans it in the background, and lists already-scanned top-level folders with their entry counts. File: `src/video_mashup/views/scan_audio_section.py`.
- `LinkTemplatesSection` lists unlinked templates by default, can show already-linked templates, suggests or searches scanned MP3s, and links the selected template to the chosen MP3. File: `src/video_mashup/views/link_templates_section.py`.
- `fill_audio_match_list` puts scanned MP3 matches into the Link Templates list. File: `src/video_mashup/views/link_template_fields.py`.
- `TemplateActionButtons` shows Rename and Delete for the selected song template, asks for a new name or a delete confirmation, and runs those commands. File: `src/video_mashup/views/template_action_buttons.py`.
- `ImportSongTemplateSection` chooses a Filmora XML file, lists its audio tracks, warns when video clips will be ignored, picks a new or existing song, and imports the song template. File: `src/video_mashup/views/import_song_template_section.py`.
- `ExistingSongPicker` searches saved songs for Import Song Template and can switch to New song. File: `src/video_mashup/views/existing_song_picker.py`.
- `SongXmlChooser` chooses a Filmora XML file, lists its audio tracks, and reports how many video clips the file contains. File: `src/video_mashup/views/song_xml_chooser.py`.
- `SongPicker` searches song groups, shows a templates list and the full song list in a vertical splitter, highlights a templated song, can pick a version, and can reload the song groups. File: `src/video_mashup/views/song_picker.py`.
- `TemplatedSongsSection` lists song groups that already have a template, shows an empty-state label when none do, and reports the selected group. File: `src/video_mashup/views/templated_songs_section.py`.
- `SongGroupTable` builds a two-column song table and fills it from song groups. File: `src/video_mashup/views/song_group_table.py`.
- `StyleTemplatedSongRow` paints a templated song row with a light green background and dark green text. File: `src/video_mashup/views/style_templated_song_row.py`.
- `FillTopicCombo` fills a topic combo from group names and video counts. File: `src/video_mashup/views/fill_topic_combo.py`.
- `SourcePicker` chooses a topic or a custom list of scanned videos, can preview the files, and can reload topics and videos. File: `src/video_mashup/views/source_picker.py`.
- `TopicVideoPaths` lists the scanned video paths that belong to one topic. File: `src/video_mashup/views/topic_video_paths.py`.
- `AddVideosDialog` searches scanned videos and returns the checked paths. File: `src/video_mashup/views/add_videos_dialog.py`.
- `VideoPreviewDialog` shows the current source selection as a thumbnail grid. File: `src/video_mashup/views/video_preview_dialog.py`.
- `PreviewThumbnailIcon` builds the placeholder and fitted thumbnail icons for that grid. File: `src/video_mashup/views/preview_thumbnail_icon.py`.
- `ConfirmDialog` asks with a confirm button and Cancel, and returns whether the confirm button was clicked. File: `src/video_mashup/views/confirm_dialog.py`.
- `MashupConfirm` asks before a make when Different dates cannot help, or when only a shorter video fits. File: `src/video_mashup/views/mashup_confirm.py`.

## Error

An error is a failure a caller can catch. It has no `call`.

- `NotEnoughContentError` means a variety plan could make at least one clip but not a full video. It keeps the shorter shots and their length. File: `src/video_mashup/errors/not_enough_content_error.py`.
- `NoPhotosFound` means photo folders were given but none of them contained a still image. File: `src/video_mashup/errors/no_photos_found.py`.
