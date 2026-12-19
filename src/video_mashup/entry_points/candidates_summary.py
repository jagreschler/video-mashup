from pathlib import Path

from video_mashup.value_objects.candidates_result import CandidatesResult


def candidates_summary(*, result: CandidatesResult) -> str:
    if len(result.pairs) == 0:
        return "No match-cut candidates found."
    lines = [
        (
            f"{result.video_count} videos, {len(result.pairs)} matching pairs, "
            f"max-distance {result.max_distance}"
        ),
    ]
    rank = 1
    for pair in result.pairs:
        name_a = Path(pair.path_a).name
        name_b = Path(pair.path_b).name
        cut_count = len(pair.cuts)
        average = f"{pair.average_distance:.2f}"
        line = (
            f"{rank}. {name_a} <-> {name_b}: {cut_count} distinct cuts, "
            f"best distance {pair.best_distance}, average distance {average}"
        )
        best_similarity = None
        for cut in pair.cuts:
            if cut.similarity is None:
                continue
            if best_similarity is None or cut.similarity > best_similarity:
                best_similarity = cut.similarity
        if best_similarity is not None:
            line = f"{line}, sim {best_similarity:.2f}"
        lines.append(line)
        rank = rank + 1
    lines.append(f"Report: {result.report_path}")
    return "\n".join(lines)
