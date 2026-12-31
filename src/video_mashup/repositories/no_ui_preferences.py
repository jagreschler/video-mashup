class NoUiPreferences:
    def photo_folders(self) -> tuple[str, ...]:
        return ()

    def save_photo_folders(self, *, folders: tuple[str, ...]) -> None:
        return

    def photo_under_text(self) -> str | None:
        return None

    def save_photo_under(self, *, text: str) -> None:
        return

    def music_output_folder(self, *, default: str) -> str:
        return default

    def save_music_output_folder(self, *, folder: str) -> None:
        return

    def seamless_output_folder(self, *, default: str) -> str:
        return default

    def save_seamless_output_folder(self, *, folder: str) -> None:
        return
