import html
from urllib.parse import urlencode

from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.value_objects.video_folder import VideoFolder


class RenderVideoChoicesHtml:
    def call(self, *, topics: tuple[tuple[str, int], ...], folders: tuple[VideoFolder, ...]) -> str:
        if len(topics) == 0:
            return "<p>No topics yet. Run video-mashup scan.</p>"
        items = []
        for name, count in topics:
            items.append(self._topic(name=name, count=count, folders=folders))
        rows = "\n".join(items)
        return f"<ul>\n{rows}\n</ul>"

    def _topic(self, *, name: str, count: int, folders: tuple[VideoFolder, ...]) -> str:
        safe_name = html.escape(name)
        amount = FormatAmount()
        videos = amount.call(count=count, singular="video", plural="videos")
        text = f"{safe_name} · {videos}"
        if name == "(ungrouped)":
            return f"<li>{text}</li>"
        value = html.escape(urlencode({"topic": name}), quote=True)
        choice = f"<label><input type=\"radio\" name=\"topic\" value=\"{value}\" required> {text}</label>"
        folder_html = self._folders(topic=name, folders=folders)
        return f"<li>{choice}{folder_html}</li>"

    def _folders(self, *, topic: str, folders: tuple[VideoFolder, ...]) -> str:
        rows = []
        for folder in folders:
            if folder.topic == topic:
                rows.append(folder)
        if len(rows) == 0:
            return ""
        items = []
        amount = FormatAmount()
        for folder in rows:
            safe_name = html.escape(folder.name)
            videos = amount.call(count=len(folder.video_paths), singular="video", plural="videos")
            text = f"{safe_name} · {videos}"
            encoded = urlencode({"topic": topic, "folder": folder.name})
            value = html.escape(encoded, quote=True)
            items.append(
                f"<li><label><input type=\"radio\" name=\"topic\" value=\"{value}\" required> {text}</label></li>"
            )
        body = "\n".join(items)
        return f"\n<details>\n<summary>Folders</summary>\n<ul>\n{body}\n</ul>\n</details>"
