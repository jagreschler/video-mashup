import html
from pathlib import Path

from video_mashup.presenters.render_cut_card import RenderCutCard
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.candidates_result import CandidatesResult

_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:24px;}
h1,h2{font-weight:600;}
.muted{color:#aaa;}
.pair{margin:32px 0;padding:16px;border:1px solid #333;border-radius:8px;}
.grid{display:flex;flex-wrap:wrap;gap:16px;}
.cut{background:#1b1b1b;padding:12px;border-radius:8px;}
.cut figure{display:inline-block;margin:0 8px 8px 0;vertical-align:top;}
img{max-width:320px;height:auto;}
.missing div{width:320px;height:180px;background:#333;display:flex;align-items:center;justify-content:center;}
.caption{margin:8px 0 0;}
"""


class RenderCandidatesReport:
    def call(self, *, result: CandidatesResult, top_cuts: int, used: dict[tuple[str, str], str] | None = None) -> str:
        header = self._header(result=result)
        body = self._pairs(pairs=result.pairs, top_cuts=top_cuts, used=used)
        return (
            "<!DOCTYPE html>\n"
            "<html>\n"
            "<head>\n"
            '<meta charset="utf-8">\n'
            "<title>Match-cut candidates</title>\n"
            f"<style>{_STYLE}</style>\n"
            "</head>\n"
            "<body>\n"
            f"{header}\n"
            f"{body}\n"
            "</body>\n"
            "</html>\n"
        )

    def _header(self, *, result: CandidatesResult) -> str:
        pair_count = len(result.pairs)
        return (
            "<h1>Match-cut candidates</h1>\n"
            f"<p>Videos in database: {result.video_count}</p>\n"
            f"<p>Matching pairs found: {pair_count}</p>\n"
            f"<p>Max distance: {result.max_distance}</p>"
        )

    def _pairs(self, *, pairs: tuple[CandidatePair, ...], top_cuts: int, used: dict[tuple[str, str], str] | None) -> str:
        if len(pairs) == 0:
            return "<p>No match-cut candidates found.</p>"
        sections = []
        rank = 1
        for pair in pairs:
            used_path = None
            if used is not None:
                used_path = used.get((pair.path_a, pair.path_b))
            sections.append(self._pair(pair=pair, rank=rank, top_cuts=top_cuts, used_path=used_path))
            rank = rank + 1
        return "\n".join(sections)

    def _pair(self, *, pair: CandidatePair, rank: int, top_cuts: int, used_path: str | None) -> str:
        name_a = html.escape(Path(pair.path_a).name)
        name_b = html.escape(Path(pair.path_b).name)
        path_a = html.escape(pair.path_a)
        path_b = html.escape(pair.path_b)
        cut_count = len(pair.cuts)
        cards = []
        renderer = RenderCutCard()
        shown = pair.cuts[:top_cuts]
        for cut in shown:
            cards.append(renderer.call(cut=cut))
        grid = "\n".join(cards)
        average = f"{pair.average_distance:.2f}"
        badge = ""
        if used_path is not None:
            badge = f'<p class="used">Already used in mash-up: {html.escape(used_path)}</p>\n'
        return (
            '<section class="pair">\n'
            f"<h2>{rank}. {name_a} ↔ {name_b}</h2>\n"
            f'<p class="muted">{path_a}<br>{path_b}</p>\n'
            f"{badge}"
            f"<p>{cut_count} distinct cuts · best distance {pair.best_distance} · "
            f"average distance {average}</p>\n"
            f'<div class="grid">{grid}</div>\n'
            "</section>"
        )
