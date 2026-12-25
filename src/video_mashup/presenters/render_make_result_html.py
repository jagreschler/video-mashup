import html

from video_mashup.presenters.render_ui_html import PAGE_STYLE


class RenderMakeResultHtml:
    def call(
        self, *, song: str | None = None, clip_count: int | None = None, length_seconds: float | None = None,
        xml_path: str | None = None, error: str | None = None,
    ) -> str:
        if error is not None:
            body = f"<p>{html.escape(error)}</p>\n<p><a href=\"/\">Back</a></p>"
        else:
            safe_song = html.escape(song)
            safe_path = html.escape(xml_path)
            length = f"{length_seconds:.1f}"
            body = (
                f"<p>{safe_song}</p>\n"
                f"<p>{clip_count} clips · {length} seconds</p>\n"
                f"<p>{safe_path}</p>\n"
                "<p>File, Import Media, Import Timeline XML</p>\n"
                "<p><a href=\"/\">Back</a></p>"
            )
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Video mash-up</title>\n"
            f"<style>{PAGE_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up</h1>\n"
            f"{body}\n"
            "</body>\n</html>\n"
        )
