def seamless_topic_counts(
    *, groups: tuple[str, ...], topics: tuple[tuple[str, int], ...],
) -> tuple[tuple[str, int], ...]:
    counts = {}
    for name, count in topics:
        counts[name] = count
    chosen = []
    for name in groups:
        count = counts.get(name, 0)
        chosen.append((name, count))
    chosen_topics = tuple(chosen)
    return chosen_topics
