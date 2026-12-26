from video_mashup.commands.refresh_song_template_count import RefreshSongTemplateCount


class RefreshSongTemplateCountHandler:
    def call(self, *, event) -> None:
        refresh_command = RefreshSongTemplateCount()
        refresh_command.call(db_path=event.db_path, song_id=event.song_id)
