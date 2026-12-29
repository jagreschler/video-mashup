from importlib.metadata import version

from video_mashup.entry_points.candidates_subcommand import candidates_subcommand
from video_mashup.entry_points.cli_parser import build_parser
from video_mashup.entry_points.delete_template_subcommand import DeleteTemplateSubcommand
from video_mashup.entry_points.embed_subcommand import embed_subcommand
from video_mashup.entry_points.export_review_subcommand import ExportReviewSubcommand
from video_mashup.entry_points.export_subcommand import export_subcommand
from video_mashup.entry_points.forget_subcommand import forget_subcommand
from video_mashup.entry_points.groups_subcommand import groups_subcommand
from video_mashup.entry_points.matches_subcommand import matches_subcommand
from video_mashup.entry_points.plan_subcommand import plan_subcommand
from video_mashup.entry_points.preview_subcommand import preview_subcommand
from video_mashup.entry_points.prune_subcommand import prune_subcommand
from video_mashup.entry_points.replace_template_subcommand import ReplaceTemplateSubcommand
from video_mashup.entry_points.rename_group_subcommand import rename_group_subcommand
from video_mashup.entry_points.scan_audio_subcommand import scan_audio_subcommand
from video_mashup.entry_points.scan_song_subcommand import scan_song_subcommand
from video_mashup.entry_points.scan_subcommand import scan_subcommand
from video_mashup.entry_points.templates_subcommand import TemplatesSubcommand
from video_mashup.entry_points.ui_subcommand import ui_subcommand


def main(argv: list[str] | None = None) -> None:
    package_version = version("video-mashup")
    parser = build_parser(package_version=package_version)
    arguments = parser.parse_args(argv)
    if arguments.command == "scan":
        scan_subcommand(folder=arguments.folder, fps=arguments.fps, db_path=arguments.db, group=arguments.group)
        return
    if arguments.command == "scan-audio":
        scan_audio_subcommand(folder=arguments.folder, db_path=arguments.db)
        return
    if arguments.command == "scan-song":
        scan_song_subcommand(
            path=arguments.path, name=arguments.name, audio_path=arguments.audio,
            threshold=arguments.threshold, min_gap=arguments.min_gap, db_path=arguments.db,
            force=arguments.force,
        )
        return
    if arguments.command == "candidates":
        candidates_subcommand(
            db_path=arguments.db, max_distance=arguments.max_distance, top_pairs=arguments.top_pairs,
            top_cuts=arguments.top_cuts, report_path=arguments.report, open_browser=arguments.no_open is False,
            different_dates=arguments.different_dates, group=arguments.group,
            min_similarity=arguments.min_similarity, visual_score=arguments.no_visual_score is False,
            name=arguments.name, same_name=arguments.same_name, orientation=arguments.orientation,
        )
        return
    if arguments.command == "plan":
        photo_folders = ()
        if arguments.photo_folder is not None:
            photo_folders = tuple(arguments.photo_folder)
        plan_subcommand(
            video_names=tuple(arguments.videos), db_path=arguments.db, output_path=arguments.output,
            target_length=arguments.target_length, min_shot=arguments.min_shot, max_shot=arguments.max_shot,
            max_distance=arguments.max_distance, different_dates=arguments.different_dates,
            min_similarity=arguments.min_similarity, refine=arguments.no_refine is False,
            group=arguments.group, name=arguments.name, same_name=arguments.same_name,
            pairs_dir=arguments.pairs_dir, top_pairs=arguments.top_pairs,
            max_videos=arguments.max_videos, count=arguments.count, output_dir=arguments.output_dir,
            song=arguments.song, strategy=arguments.strategy, orientation=arguments.orientation,
            min_visual_score=arguments.min_visual_score, recap_length=arguments.recap_length,
            photo_folders=photo_folders, photo_under=arguments.photo_under,
        )
        return
    if arguments.command == "preview":
        preview_subcommand(path=arguments.path, output_path=arguments.output, open_browser=arguments.no_open is False)
        return
    if arguments.command == "export":
        export_subcommand(
            project_path=arguments.project, output_path=arguments.output, fps=arguments.fps, name=arguments.name,
            db_path=arguments.db, audio_path=arguments.audio,
        )
        return
    if arguments.command == "export-review":
        runner = ExportReviewSubcommand()
        runner.call(
            song_name=arguments.song, output_path=arguments.output, db_path=arguments.db, fps=arguments.fps,
            template_name=arguments.template,
        )
        return
    if arguments.command == "replace-template":
        runner = ReplaceTemplateSubcommand()
        runner.call(
            song_name=arguments.song, xml_path=arguments.xml_path, db_path=arguments.db,
            quiet_track=arguments.quiet_track, song_tracks=arguments.song_tracks, audio_path=arguments.audio,
        )
        return
    if arguments.command == "delete-template":
        runner = DeleteTemplateSubcommand()
        runner.call(name=arguments.name, db_path=arguments.db)
        return
    if arguments.command == "templates":
        runner = TemplatesSubcommand()
        runner.call(song_name=arguments.song, db_path=arguments.db)
        return
    if arguments.command == "prune":
        prune_subcommand(folder=arguments.folder, db_path=arguments.db)
        return
    if arguments.command == "embed":
        embed_subcommand(db_path=arguments.db, group=arguments.group, batch_size=arguments.batch_size)
        return
    if arguments.command == "groups":
        groups_subcommand(group=arguments.group, db_path=arguments.db)
        return
    if arguments.command == "rename-group":
        rename_group_subcommand(old=arguments.old, new=arguments.new, db_path=arguments.db)
        return
    if arguments.command == "matches":
        matches_subcommand(
            db_path=arguments.db, min_similarity=arguments.min_similarity,
            max_distance=arguments.max_distance, group=arguments.group,
        )
        return
    if arguments.command == "forget":
        forget_subcommand(path=arguments.path, group=arguments.group, db_path=arguments.db)
        return
    if arguments.command == "ui":
        ui_subcommand(db_path=arguments.db)
        return
    parser.print_help()


if __name__ == "__main__":
    main()
