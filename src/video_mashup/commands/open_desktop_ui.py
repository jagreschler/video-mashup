from PySide6.QtWidgets import QApplication

from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.ui_preferences import UiPreferences
from video_mashup.views.mashup_window import MashupWindow


class OpenDesktopUi:
    def call(self, *, db_path: str, output_folder: str = ".") -> None:
        app = QApplication.instance()
        if app is None:
            app = QApplication([])
        loader = LoadUiChoices()
        choices = loader.call(db_path=db_path)
        preferences = UiPreferences()
        window = MashupWindow(
            db_path=db_path, choices=choices, output_folder=output_folder, preferences=preferences,
        )
        window.show()
        app.exec()
