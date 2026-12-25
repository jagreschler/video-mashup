import html
from urllib.parse import urlencode


class RenderVideoChoicesHtml:
    def call(
        self,
        *,
        topics: tuple[tuple[str, int], ...],
        folders: tuple[tuple[str, tuple[tuple[str, str, int, tuple[str, ...]], ...]], ...],
    ) -> str:
        if len(topics) == 0:
            return self._section(title="Topics", body="<p>No topics yet. Run video-mashup scan.</p>")
        items = []
        for name, count in topics:
            items.append(self._topic(name=name, count=count, folders=folders))
        rows = "\n".join(items)
        return self._section(title="Topics", body=f"<ul>\n{rows}\n</ul>")

    def _topic(
        self,
        *,
        name: str,
        count: int,
        folders: tuple[tuple[str, tuple[tuple[str, str, int, tuple[str, ...]], ...]], ...],
    ) -> str:
        safe_name = html.escape(name)
        videos = self._amount(count=count, singular="video", plural="videos")
        text = f"{safe_name} · {videos}"
        if name == "(ungrouped)":
            return f"<li>{text}</li>"
        value = html.escape(urlencode({"topic": name}), quote=True)
        choice = f"<label><input type=\"radio\" name=\"topic\" value=\"{value}\" required> {text}</label>"
        folder_html = self._folders(topic=name, folders=folders)
        return f"<li>{choice}{folder_html}</li>"

    def _folders(
        self,
        *,
        topic: str,
        folders: tuple[tuple[str, tuple[tuple[str, str, int, tuple[str, ...]], ...]], ...],
    ) -> str:
        rows = ()
        for name, topic_folders in folders:
            if name == topic:
                rows = topic_folders
        if len(rows) == 0:
            return ""
        items = []
        for shown, _full, count, _paths in rows:
            safe_shown = html.escape(shown)
            videos = self._amount(count=count, singular="video", plural="videos")
            text = f"{safe_shown} · {videos}"
            encoded = urlencode({"topic": topic, "folder": shown})
            value = html.escape(encoded, quote=True)
            items.append(
                f"<li><label><input type=\"radio\" name=\"topic\" value=\"{value}\" required> {text}</label></li>"
            )
        body = "\n".join(items)
        return f"\n<details>\n<summary>Folders</summary>\n<ul>\n{body}\n</ul>\n</details>"

    def _section(self, *, title: str, body: str) -> str:
        return f"<section>\n<h2>{title}</h2>\n{body}\n</section>"

    def _amount(self, *, count: int, singular: str, plural: str) -> str:
        if count == 1:
            return f"1 {singular}"
        return f"{count} {plural}"
