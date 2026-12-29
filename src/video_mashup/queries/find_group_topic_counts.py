class FindGroupTopicCounts:
    def call(
        self, *, groups: tuple[str, ...], topics: tuple[tuple[str, int], ...],
    ) -> tuple[tuple[str, int], ...]:
        counts = {}
        for name, count in topics:
            counts[name] = count
        chosen = []
        for name in groups:
            count = counts.get(name, 0)
            chosen.append((name, count))
        return tuple(chosen)
