from PySide6.QtCore import QObject
from PySide6.QtWidgets import QLabel, QPushButton

from video_mashup.errors.no_photos_found import NoPhotosFound
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.views.background_task_runner import BackgroundTaskRunner
from video_mashup.views.status_bar import StatusBar


class TabMakeRunner(QObject):
    def __init__(
        self, *, button: QPushButton, status: QLabel, status_bar: StatusBar | None,
        confirm_short, parent: QObject | None = None, warn=None,
    ) -> None:
        super().__init__(parent)
        self._button = button
        self._status = status
        self._status_bar = status_bar
        self._confirm_short = confirm_short
        self._warn = warn
        self._runner = BackgroundTaskRunner(parent=self)
        self._runner.progressed.connect(self._on_progress)
        self._runner.succeeded.connect(self._on_succeeded)
        self._runner.failed.connect(self._on_failed)
        self._work = None
        self._on_done = None
        self._label = ""
        self._allow_shorter = False

    def is_running(self) -> bool:
        running = self._runner.is_running()
        return running

    def start(self, *, label: str, work, on_done) -> None:
        if self.is_running() is True:
            return
        self._work = work
        self._on_done = on_done
        self._label = label
        self._begin(allow_shorter=False)

    def _begin(self, *, allow_shorter: bool) -> None:
        self._allow_shorter = allow_shorter
        self._button.setEnabled(False)
        if self._status_bar is not None:
            self._status_bar.start(label=self._label)
        self._runner.start(work=self._call_work)

    def _call_work(self, report):
        result = self._work(report, self._allow_shorter)
        return result

    def _on_progress(self, done: int, total: int, label: str) -> None:
        if self._status_bar is None:
            return
        self._status_bar.update_progress(done=done, total=total, label=label)

    def _on_succeeded(self, result) -> None:
        self._button.setEnabled(True)
        if self._status_bar is not None:
            self._status_bar.finish()
        if self._on_done is not None:
            self._on_done(result)

    def _on_failed(self, error) -> None:
        short = isinstance(error, NotEnoughContentError)
        if short is True:
            allowed = self._confirm_short(error)
            if allowed is True:
                self._begin(allow_shorter=True)
                return
            self._idle()
            return
        photo_missing = isinstance(error, NoPhotosFound)
        if photo_missing is True and self._warn is not None:
            message = str(error)
            self._warn(message)
            self._idle()
            return
        message = str(error)
        self._status.setText(message)
        self._idle()

    def _idle(self) -> None:
        self._button.setEnabled(True)
        if self._status_bar is not None:
            self._status_bar.finish()
