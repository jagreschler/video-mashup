from PySide6.QtCore import QObject, QThread, Signal

from video_mashup.views.background_task_worker import BackgroundTaskWorker


class BackgroundTaskRunner(QObject):
    succeeded = Signal(object)
    failed = Signal(object)
    progressed = Signal(int, int, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: BackgroundTaskWorker | None = None

    def is_running(self) -> bool:
        thread = self._thread
        if thread is None:
            return False
        running = thread.isRunning()
        return running

    def start(self, *, work) -> None:
        if self.is_running() is True:
            return
        thread = QThread()
        worker = BackgroundTaskWorker(work=work)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.succeeded.connect(self._on_succeeded)
        worker.failed.connect(self._on_failed)
        worker.progressed.connect(self.progressed)
        self._thread = thread
        self._worker = worker
        thread.start()

    def _on_succeeded(self, result) -> None:
        self._cleanup()
        self.succeeded.emit(result)

    def _on_failed(self, error) -> None:
        self._cleanup()
        self.failed.emit(error)

    def _cleanup(self) -> None:
        thread = self._thread
        worker = self._worker
        self._thread = None
        self._worker = None
        if thread is not None:
            thread.quit()
            thread.wait()
        if worker is not None:
            worker.deleteLater()
