from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength


def run_music_video_make(
    *, db_path: str, output_folder: str, topic: str | None, song_name: str,
    orientation: str, different_dates: bool, allow_shorter: bool,
    video_names: tuple[str, ...], photo_folders: tuple[str, ...],
    photo_under: float, report,
):
    maker = MakeMashup()
    made = maker.call(
        db_path=db_path, output_folder=output_folder, topic=topic, song_name=song_name,
        orientation=orientation, different_dates=different_dates, allow_shorter=allow_shorter,
        video_names=video_names, on_progress=report,
        photo_folders=photo_folders, photo_under=photo_under,
    )
    return made


def bind_music_video_short(*, prompts, parent, confirm):
    def confirm_short(error: NotEnoughContentError) -> bool:
        allowed = prompts.shorter(parent=parent, confirm=confirm, error=error)
        return allowed
    return confirm_short


def music_video_made_text(*, song_name: str, made) -> str:
    formatter = FormatLength()
    length = formatter.call(seconds=made.duration_seconds)
    amount = FormatAmount()
    clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
    text = f"Made {song_name} ({clips}, {length}) -> {made.output_path}"
    return text
