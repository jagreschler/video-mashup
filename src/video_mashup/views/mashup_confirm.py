from PySide6.QtWidgets import QWidget

from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.presenters.format_length import FormatLength
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.views.confirm_dialog import ConfirmDialog


class MashupConfirm:
    def dates(
        self, *, parent: QWidget, confirm: ConfirmDialog, db_path: str, topic: str | None,
        video_names: tuple[str, ...], orientation: str,
    ) -> bool:
        checker = NeedsDateWarning()
        needed = checker.call(
            db_path=db_path, topic=topic, orientation=orientation, video_names=video_names,
        )
        if needed is False:
            return True
        message = "Different dates won't do anything. Every video of that orientation has the same date."
        allowed = confirm.call(parent=parent, message=message, button="Make it anyway")
        return allowed

    def shorter(self, *, parent: QWidget, confirm: ConfirmDialog, error: NotEnoughContentError) -> bool:
        formatter = FormatLength()
        length = formatter.call(seconds=error.length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        allowed = confirm.call(parent=parent, message=message, button="Make the shorter one")
        return allowed
