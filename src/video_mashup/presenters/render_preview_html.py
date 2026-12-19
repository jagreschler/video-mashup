import html

from video_mashup.value_objects.preview_clip import PreviewClip
from video_mashup.value_objects.preview_mashup import PreviewMashup

_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:24px;}
h1,h2{font-weight:600;}
.muted{color:#aaa;}
.mashup{margin:32px 0;padding:16px;border:1px solid #333;border-radius:8px;}
.strip{display:flex;flex-wrap:wrap;gap:12px;}
.clip{background:#1b1b1b;padding:8px;border-radius:8px;width:240px;margin:0;}
img{width:240px;height:auto;display:block;}
.missing div{width:240px;height:135px;background:#333;display:flex;align-items:center;justify-content:center;}
.caption{margin:8px 0 0;}
"""


class RenderPreviewHtml:
    def call(self, *, mashups: tuple[PreviewMashup, ...]) -> str:
        cards = []
        for mashup in mashups:
            cards.append(self._card(mashup=mashup))
        body = "\n".join(cards)
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n<title>Mash-up preview</title>\n'
            f"<style>{_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up preview</h1>\n"
            f"{body}\n</body>\n</html>\n"
        )

    def _card(self, *, mashup: PreviewMashup) -> str:
        name = html.escape(mashup.name)
        xml_name = html.escape(mashup.xml_name)
        song = ""
        if mashup.song_name is not None:
            song = f"<p>Song: {html.escape(mashup.song_name)}</p>\n"
        videos = []
        for video_name in mashup.video_names:
            videos.append(html.escape(video_name))
        video_line = ", ".join(videos)
        clip_note = f"{mashup.clip_count} clips"
        if len(mashup.clips) < mashup.clip_count:
            clip_note = f"{mashup.clip_count} clips, showing {len(mashup.clips)}"
        strip = []
        for clip in mashup.clips:
            strip.append(self._clip(clip=clip))
        figures = "\n".join(strip)
        duration = f"{mashup.duration_seconds:.3f}"
        return (
            '<section class="mashup">\n'
            f"<h2>{name}</h2>\n"
            f"<p>Open {xml_name} in Filmora.</p>\n"
            f"{song}"
            f"<p>{clip_note} · {duration} seconds</p>\n"
            f"<p class=\"muted\">{video_line}</p>\n"
            f'<div class="strip">\n{figures}\n</div>\n'
            "</section>"
        )

    def _clip(self, *, clip: PreviewClip) -> str:
        name = html.escape(clip.video_name)
        duration = f"{clip.duration_seconds:.3f}s"
        caption = f"{clip.index}. {duration}"
        if clip.thumbnail is None:
            return (
                '<figure class="clip missing">'
                "<div>Video file not found</div>"
                f'<p class="caption">{html.escape(caption)}</p>'
                "</figure>"
            )
        source = html.escape(clip.thumbnail, quote=True)
        return (
            '<figure class="clip">'
            f'<img src="{source}" alt="{name}">'
            f'<p class="caption">{html.escape(caption)}</p>'
            "</figure>"
        )
