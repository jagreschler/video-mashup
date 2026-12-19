import html
from pathlib import Path

from video_mashup.commands.read_frame_thumbnail import ReadFrameThumbnail
from video_mashup.queries.format_timestamp import FormatTimestamp
from video_mashup.value_objects.match_cut import MatchCut


class RenderCutCard:
    def call(self, *, cut: MatchCut) -> str:
        left = self._side(path=cut.path_a, time=cut.time_a)
        right = self._side(path=cut.path_b, time=cut.time_b)
        clock = FormatTimestamp()
        label_a = clock.call(time=cut.time_a)
        label_b = clock.call(time=cut.time_b)
        caption = f"{label_a} ↔ {label_b} · distance: {cut.distance}"
        if cut.similarity is not None:
            caption = f"{caption} · sim {cut.similarity:.2f}"
        return (
            '<div class="cut">'
            f"{left}{right}"
            f'<p class="caption">{html.escape(caption)}</p>'
            "</div>"
        )

    def _side(self, *, path: str, time: float) -> str:
        reader = ReadFrameThumbnail()
        thumbnail = reader.call(path=path, time=time)
        file_path = Path(path)
        name = html.escape(file_path.name)
        if thumbnail is None:
            return (
                '<figure class="missing">'
                "<div>Video file not found</div>"
                f"<figcaption>{name}</figcaption>"
                "</figure>"
            )
        source = html.escape(thumbnail, quote=True)
        return (
            "<figure>"
            f'<img src="{source}" alt="{name}">'
            f"<figcaption>{name}</figcaption>"
            "</figure>"
        )
