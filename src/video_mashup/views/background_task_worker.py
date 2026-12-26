from PySide6.QtCore import QObject, Signal


class BackgroundTaskWorker(QObject):
    succeeded = Signal(object)
    failed = Signal(object)
    progressed = Signal(int, int, str)

    def __init__(self, *, work) -> None:
        super().__init__()
        self._work = work

    def run(self) -> None:
        try:
            result = self._work(self._report)
        except Exception as error:
            self.failed.emit(error)
            return
        self.succeeded.emit(result)

    def _report(self, done: int, total: int, label: str) -> None:
        self.progressed.emit(done, total, label)
